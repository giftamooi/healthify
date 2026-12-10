"""Lupa password dan ganti password.

Lupa password: kode 6 digit dikirim ke email akun, berlaku 30 menit, sekali pakai,
maksimal 5 kali salah ketik dan 3 permintaan per jam. Hanya hash kode yang disimpan.
Jawaban "kirim kode" selalu sama, ada atau tidak akunnya, supaya email orang lain
tidak bisa ditebak lewat endpoint ini.
"""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from . import federation, mailer
from .db import get_db
from .security import current_user, hash_password, has_password, verify_password

router = APIRouter(prefix="/api", tags=["auth"])

RESET_TTL_MINUTES = 30
RESET_MAX_ATTEMPTS = 5
RESET_REQUESTS_PER_HOUR = 3
SENT_MESSAGE = "Kalau email itu terdaftar, kode untuk mengganti password sudah dikirim. Cek juga folder Spam."
BAD_CODE = "Kode salah atau sudah kedaluwarsa. Minta kode baru kalau perlu."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _code_hash(user_id: int, code: str) -> str:
    return hashlib.sha256(f"reset:{user_id}:{code}".encode()).hexdigest()


def _rate(key: str) -> None:
    try:
        federation.check_rate(key)
    except federation.FederationError:
        raise HTTPException(429, "Terlalu sering mencoba, tunggu sebentar")


class ForgotIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"email": "kamu@contoh.com"}]})
    email: str = Field(min_length=3, max_length=254)


class ResetIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"email": "kamu@contoh.com", "code": "123456", "new_password": "passwordbaru123"}]})
    email: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$", description="Kode 6 digit dari email")
    new_password: str = Field(min_length=8, max_length=128)


class ChangeIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"current_password": "passwordlama", "new_password": "passwordbaru123"}]})
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class MessageOut(BaseModel):
    message: str


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/auth/password/forgot", status_code=202, response_model=MessageOut,
             summary="Lupa password: kirim kode ke email",
             description=(
                 "Selalu menjawab 202 dengan pesan yang sama, ada atau tidak akunnya. Kode 6 digit berlaku "
                 f"{RESET_TTL_MINUTES} menit, maksimal {RESET_REQUESTS_PER_HOUR} kode per jam per akun."
             ))
def forgot_password(body: ForgotIn, request: Request, tasks: BackgroundTasks, db=Depends(get_db)):
    email = body.email.strip().lower()
    _rate(f"forgot-ip:{_client_ip(request)}")
    user = db.execute("SELECT id, email FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        return {"message": SENT_MESSAGE}
    now = _now()
    recent = db.execute("SELECT COUNT(*) FROM password_resets WHERE user_id = ? AND created_at > ?",
                        (user["id"], _iso(now - timedelta(hours=1)))).fetchone()[0]
    if recent >= RESET_REQUESTS_PER_HOUR:
        return {"message": SENT_MESSAGE}
    code = f"{secrets.randbelow(10**6):06d}"
    # kode lama dibatalkan; barisnya tetap untuk menghitung batas per jam
    db.execute("UPDATE password_resets SET expires_at = created_at WHERE user_id = ? AND used_at IS NULL", (user["id"],))
    db.execute(
        "INSERT INTO password_resets (user_id, code_hash, email, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
        (user["id"], _code_hash(user["id"], code), user["email"], _iso(now),
         _iso(now + timedelta(minutes=RESET_TTL_MINUTES))),
    )
    db.commit()
    tasks.add_task(mailer.send_password_reset, user["email"], code)
    return {"message": SENT_MESSAGE}


@router.post("/auth/password/reset", response_model=MessageOut, responses={400: {"description": BAD_CODE}},
             summary="Lupa password: atur password baru dengan kode dari email",
             description="Kode yang benar juga menandai email sebagai terverifikasi, karena pengguna terbukti bisa membuka email itu.")
def reset_password(body: ResetIn, request: Request, db=Depends(get_db)):
    email = body.email.strip().lower()
    _rate(f"reset-ip:{_client_ip(request)}")
    user = db.execute("SELECT id, email FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        raise HTTPException(400, BAD_CODE)
    row = db.execute(
        "SELECT * FROM password_resets WHERE user_id = ? AND used_at IS NULL ORDER BY id DESC LIMIT 1",
        (user["id"],),
    ).fetchone()
    now = _iso(_now())
    if row is None or row["expires_at"] < now or row["attempts"] >= RESET_MAX_ATTEMPTS or row["email"] != user["email"]:
        raise HTTPException(400, BAD_CODE)
    if not hmac.compare_digest(row["code_hash"], _code_hash(user["id"], body.code)):
        db.execute("UPDATE password_resets SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
        db.commit()
        raise HTTPException(400, BAD_CODE)
    db.execute("UPDATE password_resets SET used_at = ? WHERE id = ?", (now, row["id"]))
    db.execute("UPDATE users SET password_hash = ?, email_verified_at = COALESCE(email_verified_at, ?) WHERE id = ?",
               (hash_password(body.new_password), now, user["id"]))
    db.commit()
    return {"message": "Password baru tersimpan. Silakan masuk dengan password baru."}


@router.post("/auth/password/change", response_model=MessageOut, responses={400: {"description": "Password lama salah"}},
             summary="Ganti password (sudah masuk)",
             description="Wajib mengisi password lama. Akun yang dibuat lewat Teduh/TidurKu dan belum punya password "
                         "memakai `POST /api/auth/password` (Akun bersama) untuk mengatur password pertama.")
def change_password(body: ChangeIn, user=Depends(current_user), db=Depends(get_db)):
    _rate(f"change:{user['id']}")
    if not has_password(user) or not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(400, "Password lama salah")
    if body.new_password == body.current_password:
        raise HTTPException(400, "Password baru harus berbeda dari password lama")
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(body.new_password), user["id"]))
    db.commit()
    return {"message": "Password berhasil diganti"}
