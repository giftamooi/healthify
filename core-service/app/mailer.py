"""Pengiriman email verifikasi.

Bila SMTP_USER dan SMTP_PASSWORD diisi di .env, email benar-benar dikirim
(misalnya Gmail SMTP dengan App Password). Bila belum diisi dan APP_ENV bukan
"production", isi email dicetak ke log server supaya bisa diuji tanpa email.
"""
import logging
import os
import smtplib
from email.message import EmailMessage

log = logging.getLogger("healthify.mailer")
log.setLevel(logging.INFO)
if not log.handlers:  # tampil di `docker compose logs core-service`
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    log.addHandler(_h)


def _configured() -> bool:
    return bool(os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"))


def is_production() -> bool:
    return os.getenv("APP_ENV", "").lower() == "production"


def send_verification(to: str, code: str, link: str) -> None:
    subject = "Kode verifikasi email Healthify"
    body = (
        "Halo!\n\n"
        f"Kode verifikasi email Healthify kamu: {code}\n\n"
        "Ketik kode itu di aplikasi Healthify (Profil > Akun bersama), atau buka tautan ini:\n"
        f"{link}\n\n"
        "Kode dan tautan berlaku 24 jam dan hanya bisa dipakai sekali.\n"
        "Kalau kamu tidak mendaftar di Healthify, abaikan email ini.\n"
    )
    if not _configured():
        if is_production():
            log.warning("email verifikasi untuk %s tidak terkirim: SMTP belum diisi", to)
        else:
            log.info("[email-dev] ke=%s kode=%s tautan=%s", to, code, link)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.getenv("MAIL_FROM") or os.getenv("SMTP_USER")
    msg["To"] = to
    msg.set_content(body)
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    try:
        with smtplib.SMTP(host, port, timeout=15) as s:
            s.starttls()
            s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            s.send_message(msg)
        log.info("email verifikasi terkirim ke %s", to)
    except (smtplib.SMTPException, OSError) as exc:
        # Jangan catat kode atau tautan di sini
        log.warning("gagal mengirim email verifikasi ke %s: %s", to, exc)
