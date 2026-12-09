"""Akun bersama Teduh, Healthify, TidurKu (federasi login).

Mengikuti dokumen "Kesepakatan Akun Bersama". Healthify berperan sebagai
penerbit (menandatangani token jaminan) dan penerima (memeriksa token jaminan
dari Teduh dan TidurKu). Token ditandatangani EdDSA (Ed25519).

Membuat kunci baru (jalankan sekali, salin hasilnya ke .env):
    python -m app.federation genkey
"""
import base64
import os
import re
import secrets
import sys
import threading
import time
from collections import defaultdict, deque

import httpx
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

SELF = "healthify"
APPS = ("teduh", "healthify", "tidurku")
TOKEN_TTL = 120          # masa berlaku token jaminan (detik)
CLOCK_LEEWAY = 60        # toleransi selisih jam
JTI_TTL = 300            # jti disimpan 5 menit
JWKS_TTL = 600           # JWKS penerbit disimpan maksimal 10 menit
JWKS_REFRESH_MIN = 30    # jeda minimal ambil ulang JWKS saat kid tidak dikenal
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USER_AGENT = "Healthify-Federation/1.0"

DEFAULT_ISSUERS = {
    "teduh": "https://teduh.stei.site/api",
    "tidurku": "https://nomtan.stei.fun/api",
}


class FederationError(Exception):
    """Galat dengan kode sesuai tabel di dokumen kesepakatan."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


# ---------- kunci milik Healthify ----------
def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def kid() -> str:
    return os.getenv("FEDERATION_KID", "healthify-1")


def private_key() -> Ed25519PrivateKey | None:
    """Kunci privat dari .env (PEM yang di-base64 supaya muat satu baris)."""
    raw = os.getenv("FEDERATION_PRIVATE_KEY", "").strip()
    if not raw:
        return None
    pem = base64.b64decode(raw)
    key = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise RuntimeError("FEDERATION_PRIVATE_KEY harus kunci Ed25519")
    return key


def jwks() -> dict:
    key = private_key()
    if key is None:
        return {"keys": []}
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"keys": [{"kty": "OKP", "crv": "Ed25519", "x": _b64url(pub),
                      "kid": kid(), "alg": "EdDSA", "use": "sig"}]}


def issue_token(user_id: int, email: str, email_verified: bool, audience: str) -> str:
    key = private_key()
    if key is None:
        raise FederationError(503, "FEDERATION_NOT_CONFIGURED", "Kunci federasi Healthify belum diatur")
    now = int(time.time())
    claims = {
        "iss": SELF,
        "aud": audience,
        "sub": str(user_id),
        "email": email.strip().lower(),
        "email_verified": bool(email_verified),
        "iat": now,
        "exp": now + TOKEN_TTL,
        "jti": secrets.token_hex(16),  # 128 bit
    }
    return jwt.encode(claims, key, algorithm="EdDSA", headers={"kid": kid()})


# ---------- kunci publik penerbit lain ----------
def issuers() -> dict[str, str]:
    """Alamat dasar penerbit. Bisa diganti lewat FEDERATION_ISSUERS=teduh=https://...,tidurku=https://..."""
    out = dict(DEFAULT_ISSUERS)
    for part in os.getenv("FEDERATION_ISSUERS", "").split(","):
        if "=" in part:
            name, url = part.split("=", 1)
            if name.strip() in out:
                out[name.strip()] = url.strip().rstrip("/")
    return out


_jwks_cache: dict[str, tuple[float, dict]] = {}
_jwks_lock = threading.Lock()


def fetch_jwks(base_url: str) -> dict:
    resp = httpx.get(f"{base_url}/.well-known/jwks.json", timeout=10, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data.get("keys"), list):
        raise ValueError("JWKS tidak berisi keys")
    return data


def _issuer_key(iss: str, key_id: str | None) -> Ed25519PublicKey:
    base = issuers()[iss]
    with _jwks_lock:
        hit = _jwks_cache.get(iss)
        now = time.time()
        stale = hit is None or now - hit[0] > JWKS_TTL
        unknown_kid = hit is not None and not any(k.get("kid") == key_id for k in hit[1]["keys"])
        if stale or (unknown_kid and now - hit[0] > JWKS_REFRESH_MIN):
            try:
                hit = (now, fetch_jwks(base))
            except (httpx.HTTPError, ValueError) as exc:
                raise FederationError(503, "ISSUER_UNAVAILABLE", f"Kunci publik {iss} tidak bisa diambil") from exc
            _jwks_cache[iss] = hit
    for k in hit[1]["keys"]:
        if k.get("kid") == key_id and k.get("kty") == "OKP" and k.get("crv") == "Ed25519" and k.get("x"):
            return Ed25519PublicKey.from_public_bytes(_b64url_decode(k["x"]))
    raise FederationError(401, "TOKEN_INVALID", "Kunci penanda tangan tidak dikenal")


def clear_cache() -> None:
    with _jwks_lock:
        _jwks_cache.clear()
    _rate.clear()


# ---------- pemeriksaan token jaminan ----------
def verify_token(token: str) -> dict:
    """Pemeriksaan 1 sampai 5 dan 7 di dokumen. Pemeriksaan jti (6) dilakukan pemanggil."""
    invalid = FederationError(401, "TOKEN_INVALID", "Token jaminan tidak valid")
    try:
        header = jwt.get_unverified_header(token)
        unverified = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError:
        raise invalid
    if header.get("alg") != "EdDSA":
        raise invalid
    iss = unverified.get("iss")
    if iss == SELF or iss not in issuers():
        raise invalid
    key = _issuer_key(iss, header.get("kid"))
    try:
        claims = jwt.decode(
            token, key, algorithms=["EdDSA"], audience=SELF, issuer=iss, leeway=CLOCK_LEEWAY,
            options={"require": ["iss", "aud", "sub", "email", "iat", "exp", "jti"]},
        )
    except jwt.PyJWTError:
        raise invalid
    if not isinstance(claims["aud"], str):  # satu penerima saja
        raise invalid
    if not isinstance(claims["iat"], (int, float)) or claims["exp"] - claims["iat"] > TOKEN_TTL:
        raise invalid
    if claims["iat"] > time.time() + CLOCK_LEEWAY:
        raise invalid
    if not str(claims["sub"]).strip() or not EMAIL_RE.match(str(claims["email"])):
        raise invalid
    if not isinstance(claims["jti"], str) or len(claims["jti"]) < 16:
        raise invalid
    claims["email"] = claims["email"].strip().lower()
    claims["email_verified"] = claims.get("email_verified") is True
    return claims


# ---------- pembatasan laju: 10 permintaan per menit per IP dan per sub ----------
RATE_LIMIT = 10
RATE_WINDOW = 60
_rate: dict[str, deque] = defaultdict(deque)
_rate_lock = threading.Lock()


def check_rate(key: str) -> None:
    now = time.time()
    with _rate_lock:
        q = _rate[key]
        while q and now - q[0] > RATE_WINDOW:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            raise FederationError(429, "RATE_LIMITED", "Terlalu sering mencoba, tunggu sebentar")
        q.append(now)


# ---------- alat bantu ----------
def generate_key_lines() -> str:
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
    kid_value = f"healthify-{time.strftime('%Y%m%d')}"
    return f"FEDERATION_KID={kid_value}\nFEDERATION_PRIVATE_KEY={base64.b64encode(pem).decode()}"


if __name__ == "__main__":
    if sys.argv[1:] == ["genkey"]:
        print(generate_key_lines())
    else:
        print("pakai: python -m app.federation genkey")
