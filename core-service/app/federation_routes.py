"""Endpoint akun bersama (federasi) dan verifikasi email.

Galat di endpoint ini memakai bentuk {"error": {"code", "message", "details"}}
sesuai dokumen kesepakatan dengan Teduh dan TidurKu.
"""
import hashlib
import hmac
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Literal

import jwt
from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from . import federation, mailer
from .db import get_db
from .security import (
    JWT_TTL_SECONDS,
    bearer_scheme,
    create_token,
    current_user,
    hash_password,
    has_password,
    user_from_token,
    verify_password,
)

router = APIRouter(prefix="/api")

PUBLIC_BASE_URL = "https://healthify.stei.site/api"
VERIFY_TTL_HOURS = 24
VERIFY_MAX_ATTEMPTS = 5
VERIFY_REQUESTS_PER_HOUR = 3
Partner = Literal["teduh", "tidurku"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def fed_error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": details or {}}})


def _error_doc(*items: tuple[int, str]) -> dict:
    return {status: {"model": ErrorOut, "description": desc} for status, desc in items}


# ---------- skema ----------
class ErrorBody(BaseModel):
    code: str = Field(examples=["TOKEN_INVALID"])
    message: str
    details: dict = Field(default_factory=dict)


class ErrorOut(BaseModel):
    error: ErrorBody


class FederationTokenIn(BaseModel):
    audience: Partner = Field(description="Aplikasi tujuan: teduh atau tidurku")


class FederationTokenOut(BaseModel):
    token: str = Field(description="Token jaminan (JWT EdDSA), berlaku 120 detik, sekali pakai")
    expiresIn: int = 120


class FederatedIn(BaseModel):
    token: str = Field(min_length=20, description="Token jaminan dari Teduh atau TidurKu")
    password: str | None = Field(default=None, max_length=128,
                                 description="Kata sandi akun Healthify. Hanya diisi setelah balasan 409 LINK_REQUIRES_PASSWORD")


class FederatedUser(BaseModel):
    id: str
    email: str


class FederatedOut(BaseModel):
    accessToken: str = Field(description="Token masuk Healthify, dipakai sama seperti hasil /auth/login")
    expiresIn: int = JWT_TTL_SECONDS
    user: FederatedUser
    created: bool = Field(description="true bila akun Healthify baru dibuat lewat federasi")
    linked: bool = True


class LinkOut(BaseModel):
    issuer: str
    linked_at: str


class FederationStatusOut(BaseModel):
    email: str
    email_verified: bool
    has_password: bool = Field(description="false untuk akun yang lahir lewat federasi dan belum mengatur kata sandi")
    consents: dict[str, bool] = Field(description="Aplikasi yang boleh menerima token jaminan dari Healthify")
    links: list[LinkOut] = Field(description="Akun Teduh/TidurKu yang sudah tertaut ke akun Healthify ini")


class VerifyIn(BaseModel):
    token: str | None = Field(default=None, min_length=20, description="Token dari tautan email (tanpa login)")
    code: str | None = Field(default=None, pattern=r"^\d{6}$", description="Kode 6 digit dari email (wajib login)")


class PasswordIn(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
    current_password: str | None = Field(default=None, max_length=128,
                                         description="Wajib bila akun sudah punya kata sandi")


class MessageOut(BaseModel):
    message: str


# ---------- verifikasi email ----------
def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _code_hash(user_id: int, code: str) -> str:
    return _sha256(f"{user_id}:{code}")


def start_verification(db, user_id: int, email: str, tasks: BackgroundTasks) -> None:
    """Buat token + kode baru, simpan hash-nya, kirim lewat email di latar belakang."""
    token = secrets.token_urlsafe(32)          # 32 byte acak untuk tautan
    code = f"{secrets.randbelow(10**6):06d}"   # kode 6 digit untuk diketik di aplikasi
    now = _now()
    # kode lama dibatalkan (dibuat kedaluwarsa), barisnya tetap untuk menghitung batas 3 kali per jam
    db.execute("UPDATE email_verifications SET expires_at = created_at WHERE user_id = ? AND used_at IS NULL",
               (user_id,))
    db.execute(
        "INSERT INTO email_verifications (user_id, token_hash, code_hash, email, created_at, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, _sha256(token), _code_hash(user_id, code), email, _iso(now),
         _iso(now + timedelta(hours=VERIFY_TTL_HOURS))),
    )
    db.commit()
    link = f"{PUBLIC_BASE_URL}/auth/email/verify?token={token}"
    tasks.add_task(mailer.send_verification, email, code, link)


def _mark_verified(db, row) -> bool:
    """Periksa baris verifikasi; isi used_at dan email_verified_at bila lolos."""
    user = db.execute("SELECT email FROM users WHERE id = ?", (row["user_id"],)).fetchone()
    if (row["used_at"] is not None or row["expires_at"] < _iso(_now())
            or row["attempts"] >= VERIFY_MAX_ATTEMPTS or user is None or user["email"] != row["email"]):
        return False
    now = _iso(_now())
    db.execute("UPDATE email_verifications SET used_at = ? WHERE id = ?", (now, row["id"]))
    db.execute("UPDATE users SET email_verified_at = ? WHERE id = ?", (now, row["user_id"]))
    db.commit()
    return True


def _verify_by_token(db, token: str) -> bool:
    row = db.execute("SELECT * FROM email_verifications WHERE token_hash = ?", (_sha256(token),)).fetchone()
    return row is not None and _mark_verified(db, row)


def _verify_by_code(db, user_id: int, code: str) -> bool:
    row = db.execute(
        "SELECT * FROM email_verifications WHERE user_id = ? AND used_at IS NULL ORDER BY id DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if row is None:
        return False
    db.execute("UPDATE email_verifications SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
    db.commit()
    if row["attempts"] >= VERIFY_MAX_ATTEMPTS:
        return False
    if not hmac.compare_digest(row["code_hash"], _code_hash(user_id, code)):
        return False
    return _mark_verified(db, db.execute("SELECT * FROM email_verifications WHERE id = ?", (row["id"],)).fetchone())


@router.post("/auth/email/verify/request", status_code=202, tags=["akun bersama"],
             summary="Kirim ulang email verifikasi", response_model=MessageOut,
             description="Maksimal 3 kali per jam. Balasan selalu sama, apa pun keadaannya.")
def request_verification(tasks: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    since = _iso(_now() - timedelta(hours=1))
    recent = db.execute(
        "SELECT COUNT(*) FROM email_verifications WHERE user_id = ? AND created_at > ?", (user["id"], since)
    ).fetchone()[0]
    if user["email_verified_at"] is None and recent < VERIFY_REQUESTS_PER_HOUR:
        start_verification(db, user["id"], user["email"], tasks)
    return {"message": "Bila email belum terverifikasi, kode verifikasi sudah dikirim ke email."}


@router.post("/auth/email/verify", tags=["akun bersama"], summary="Tandai email terverifikasi",
             response_model=MessageOut,
             responses=_error_doc((400, "VERIFICATION_INVALID"), (401, "Kode 6 digit butuh login")),
             description="Isi `token` dari tautan email (tanpa login), **atau** `code` 6 digit (wajib login). "
                         "Token/kode berlaku 24 jam dan hanya sekali. Kode hangus setelah 5 kali salah.")
def verify_email(body: VerifyIn, creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
                 db=Depends(get_db)):
    if body.token:
        ok = _verify_by_token(db, body.token)
    elif body.code:
        user = user_from_token(db, creds.credentials) if creds else None
        if user is None:
            return fed_error(401, "UNAUTHORIZED", "Masuk dulu untuk memakai kode 6 digit")
        ok = _verify_by_code(db, user["id"], body.code)
    else:
        return fed_error(400, "INVALID_REQUEST", "Isi token atau code")
    if not ok:
        return fed_error(400, "VERIFICATION_INVALID", "Kode verifikasi salah, kedaluwarsa, atau sudah dipakai")
    return {"message": "Email terverifikasi"}


@router.get("/auth/email/verify", tags=["akun bersama"], summary="Halaman tautan verifikasi email",
            response_class=HTMLResponse, include_in_schema=False)
def verify_email_page(token: str = Query(min_length=20), db=Depends(get_db)):
    ok = _verify_by_token(db, token)
    title = "Email terverifikasi" if ok else "Tautan tidak berlaku"
    msg = ("Email Healthify kamu sudah terverifikasi. Kamu boleh menutup halaman ini."
           if ok else "Tautan salah, kedaluwarsa, atau sudah dipakai. Minta kode baru dari aplikasi Healthify.")
    html = (f"<!doctype html><html lang='id'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{escape(title)}</title></head>"
            f"<body style='font-family:sans-serif;background:#EEF7E8;color:#1D2B22;padding:40px 24px;text-align:center'>"
            f"<h1 style='color:#2E7D5B'>{escape(title)}</h1><p>{escape(msg)}</p></body></html>")
    return HTMLResponse(html, status_code=200 if ok else 400)


@router.post("/auth/password", tags=["akun bersama"], summary="Atur atau ganti kata sandi",
             response_model=MessageOut, responses=_error_doc((400, "Kata sandi lama salah")),
             description="Akun yang lahir lewat federasi belum punya kata sandi: cukup isi `new_password`. "
                         "Akun yang sudah punya kata sandi wajib mengisi `current_password`.")
def set_password(body: PasswordIn, user=Depends(current_user), db=Depends(get_db)):
    if has_password(user):
        if not body.current_password or not verify_password(body.current_password, user["password_hash"]):
            return fed_error(400, "INVALID_REQUEST", "Kata sandi lama salah")
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(body.new_password), user["id"]))
    db.commit()
    return {"message": "Kata sandi tersimpan"}


# ---------- kunci publik ----------
@router.get("/.well-known/jwks.json", tags=["akun bersama"], summary="Kunci publik Healthify (JWKS)",
            description="Dipakai Teduh dan TidurKu untuk memeriksa tanda tangan token jaminan dari Healthify.")
def get_jwks(response: Response):
    response.headers["Cache-Control"] = "public, max-age=600"
    return federation.jwks()


# ---------- status & persetujuan ----------
def _status(db, user) -> dict:
    consents = {r["audience"] for r in db.execute(
        "SELECT audience FROM federation_consents WHERE user_id = ?", (user["id"],))}
    links = db.execute("SELECT iss, linked_at FROM identity_links WHERE user_id = ? ORDER BY iss", (user["id"],))
    return {
        "email": user["email"],
        "email_verified": user["email_verified_at"] is not None,
        "has_password": has_password(user),
        "consents": {a: a in consents for a in ("teduh", "tidurku")},
        "links": [{"issuer": r["iss"], "linked_at": r["linked_at"]} for r in links],
    }


@router.get("/auth/federation", tags=["akun bersama"], summary="Status akun bersama",
            response_model=FederationStatusOut)
def federation_status(user=Depends(current_user), db=Depends(get_db)):
    return _status(db, user)


@router.put("/auth/federation/consents/{audience}", tags=["akun bersama"],
            summary="Tautkan ke Teduh / TidurKu (izin menerbitkan token jaminan)",
            response_model=FederationStatusOut,
            description="Data yang dipakai: id pengguna, email, dan status verifikasi email. "
                        "Tanpa izin ini, `POST /auth/federation-token` dibalas 403 NOT_LINKED.")
def add_consent(audience: Partner, user=Depends(current_user), db=Depends(get_db)):
    db.execute("INSERT OR IGNORE INTO federation_consents (user_id, audience, created_at) VALUES (?, ?, ?)",
               (user["id"], audience, _iso(_now())))
    db.commit()
    return _status(db, user)


@router.delete("/auth/federation/consents/{audience}", tags=["akun bersama"],
               summary="Cabut izin menerbitkan token jaminan", response_model=FederationStatusOut)
def remove_consent(audience: Partner, user=Depends(current_user), db=Depends(get_db)):
    db.execute("DELETE FROM federation_consents WHERE user_id = ? AND audience = ?", (user["id"], audience))
    db.commit()
    return _status(db, user)


# ---------- penerbit ----------
@router.post("/auth/federation-token", tags=["akun bersama"], summary="Terbitkan token jaminan",
             response_model=FederationTokenOut,
             responses=_error_doc((403, "NOT_LINKED"), (503, "FEDERATION_NOT_CONFIGURED")),
             description="Token EdDSA berlaku 120 detik untuk satu penerima. Kirim ke `POST /auth/federated` "
                         "milik aplikasi tujuan.")
def federation_token(body: FederationTokenIn, user=Depends(current_user), db=Depends(get_db)):
    consent = db.execute("SELECT 1 FROM federation_consents WHERE user_id = ? AND audience = ?",
                         (user["id"], body.audience)).fetchone()
    if consent is None:
        return fed_error(403, "NOT_LINKED", f"Pengguna belum menautkan {body.audience} di Healthify")
    try:
        token = federation.issue_token(user["id"], user["email"], user["email_verified_at"] is not None, body.audience)
    except federation.FederationError as e:
        return fed_error(e.status, e.code, e.message)
    return {"token": token, "expiresIn": federation.TOKEN_TTL}


# ---------- penerima ----------
def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _consume_jti(db, jti: str) -> bool:
    """True bila jti baru. jti dicatat 5 menit."""
    now = time.time()
    db.execute("DELETE FROM federation_jti WHERE expires_at < ?", (now,))
    try:
        db.execute("INSERT INTO federation_jti (jti, expires_at) VALUES (?, ?)", (jti, now + federation.JTI_TTL))
    except sqlite3.IntegrityError:
        return False
    return True


def _jti_used(db, jti: str) -> bool:
    return db.execute("SELECT 1 FROM federation_jti WHERE jti = ? AND expires_at >= ?",
                      (jti, time.time())).fetchone() is not None


def _success(db, user_id: int, email: str, created: bool, jti: str) -> JSONResponse | dict:
    if not _consume_jti(db, jti):
        db.rollback()
        return fed_error(401, "TOKEN_REPLAYED", "Token jaminan sudah pernah dipakai")
    db.commit()
    return {"accessToken": create_token(user_id), "expiresIn": JWT_TTL_SECONDS,
            "user": {"id": str(user_id), "email": email}, "created": created, "linked": True}


@router.post("/auth/federated", tags=["akun bersama"], summary="Tukar token jaminan dengan token masuk Healthify",
             response_model=FederatedOut,
             responses=_error_doc(
                 (401, "TOKEN_INVALID / TOKEN_REPLAYED"),
                 (409, "LINK_REQUIRES_PASSWORD / LINK_CONFLICT"),
                 (429, "RATE_LIMITED"),
                 (503, "ISSUER_UNAVAILABLE"),
             ),
             description="Menerima token dari **teduh** atau **tidurku**. Diperiksa: EdDSA, tanda tangan (JWKS penerbit), "
                         "`iss`, `aud = healthify`, masa berlaku maksimal 120 detik, `jti` sekali pakai, email dan `sub`. "
                         "Dibatasi 10 permintaan per menit per IP dan per `sub`.\n\n"
                         "Bila dibalas **409 LINK_REQUIRES_PASSWORD**, kirim lagi token yang sama (selama belum kedaluwarsa) "
                         "bersama `password` akun Healthify. Penautan hanya dilakukan sekali.")
def federated(body: FederatedIn, request: Request, db=Depends(get_db)):
    try:
        federation.check_rate(f"ip:{_client_ip(request)}")
        claims = federation.verify_token(body.token)
        federation.check_rate(f"sub:{claims['iss']}:{claims['sub']}")
    except federation.FederationError as e:
        return fed_error(e.status, e.code, e.message)
    if _jti_used(db, claims["jti"]):
        return fed_error(401, "TOKEN_REPLAYED", "Token jaminan sudah pernah dipakai")

    iss, sub, email = claims["iss"], str(claims["sub"]), claims["email"]

    # 1. tautan identitas sudah ada
    link = db.execute("SELECT user_id FROM identity_links WHERE iss = ? AND sub = ?", (iss, sub)).fetchone()
    if link is not None:
        user = db.execute("SELECT id, email FROM users WHERE id = ?", (link["user_id"],)).fetchone()
        return _success(db, user["id"], user["email"], False, claims["jti"])

    local = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    now = _iso(_now())

    # 2. belum ada akun dengan email itu: buat akun baru tanpa kata sandi (belum terverifikasi di Healthify)
    if local is None:
        cur = db.execute("INSERT INTO users (email, password_hash) VALUES (?, '')", (email,))
        db.execute("INSERT INTO identity_links (iss, sub, user_id, linked_at) VALUES (?, ?, ?, ?)",
                   (iss, sub, cur.lastrowid, now))
        return _success(db, cur.lastrowid, email, True, claims["jti"])

    # 4. satu akun lokal hanya boleh tertaut ke satu sub per penerbit
    other = db.execute("SELECT sub FROM identity_links WHERE user_id = ? AND iss = ?", (local["id"], iss)).fetchone()
    if other is not None:
        return fed_error(409, "LINK_CONFLICT", f"Akun Healthify ini sudah tertaut ke akun {iss} lain")

    # 3. ada akun dengan email itu
    auto = claims["email_verified"] and local["email_verified_at"] is not None
    by_password = (body.password is not None and has_password(local)
                   and verify_password(body.password, local["password_hash"]))
    if not (auto or by_password):
        return fed_error(409, "LINK_REQUIRES_PASSWORD",
                         "Masukkan kata sandi Healthify sekali untuk menyambungkan akun")
    db.execute("INSERT INTO identity_links (iss, sub, user_id, linked_at) VALUES (?, ?, ?, ?)",
               (iss, sub, local["id"], now))
    return _success(db, local["id"], local["email"], False, claims["jti"])


@router.delete("/auth/federation/link", status_code=204, tags=["akun bersama"],
               summary="Putuskan tautan identitas",
               description="Menghapus tautan akun Teduh/TidurKu ke akun Healthify ini. Akun Healthify tetap ada. "
                           "Isi `issuer` untuk memutus satu aplikasi saja.")
def delete_link(issuer: Partner | None = Query(default=None), user=Depends(current_user), db=Depends(get_db)):
    if issuer:
        db.execute("DELETE FROM identity_links WHERE user_id = ? AND iss = ?", (user["id"], issuer))
    else:
        db.execute("DELETE FROM identity_links WHERE user_id = ?", (user["id"],))
    db.commit()
    return Response(status_code=204)
