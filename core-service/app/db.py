"""Penyimpanan data (SQLite). Satu file database di volume /data."""
import os
import sqlite3


def _db_path() -> str:
    return os.getenv("DB_PATH", "/data/Healthify.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    latitude      REAL,
    longitude     REAL,
    vulnerabilities TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS medicines (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name             TEXT NOT NULL,
    dose_per_intake  REAL NOT NULL,
    intakes_per_day  INTEGER NOT NULL,
    stock_units      REAL NOT NULL,
    unit             TEXT,
    category         TEXT
);
-- Catatan minum obat (dipakai misi harian dan riwayat)
CREATE TABLE IF NOT EXISTS intake_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    medicine_id INTEGER REFERENCES medicines(id) ON DELETE SET NULL,
    taken_at    TEXT NOT NULL
);
-- Satu baris per jenis aksi per hari: dasar poin, misi, dan hari beruntun
CREATE TABLE IF NOT EXISTS activity_log (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind    TEXT NOT NULL,
    day     TEXT NOT NULL,
    points  INTEGER NOT NULL,
    PRIMARY KEY (user_id, kind, day)
);
-- Apotek favorit: salinan data supaya tetap bisa dibuka saat peta tidak merespons
CREATE TABLE IF NOT EXISTS pharmacy_favorites (
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pharmacy_id   TEXT NOT NULL,
    name          TEXT NOT NULL,
    latitude      REAL NOT NULL,
    longitude     REAL NOT NULL,
    address       TEXT,
    opening_hours TEXT,
    created_at    TEXT NOT NULL,
    PRIMARY KEY (user_id, pharmacy_id)
);
-- Kode Teduh milik pengguna (bentuk B integrasi Teduh)
CREATE TABLE IF NOT EXISTS integrations (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    teduh_code TEXT,
    teduh_linked_at TEXT
);
-- Akun bersama (federasi) dengan Teduh dan TidurKu
-- Tautan identitas: pengguna `sub` dari penerbit `iss` = akun Healthify nomor sekian
CREATE TABLE IF NOT EXISTS identity_links (
    iss       TEXT NOT NULL,
    sub       TEXT NOT NULL,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    linked_at TEXT NOT NULL,
    PRIMARY KEY (iss, sub),
    UNIQUE (user_id, iss)
);
-- Persetujuan pengguna: Healthify boleh menerbitkan token jaminan untuk aplikasi ini
CREATE TABLE IF NOT EXISTS federation_consents (
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    audience   TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, audience)
);
-- jti token jaminan yang sudah dipakai (disimpan 5 menit)
CREATE TABLE IF NOT EXISTS federation_jti (
    jti        TEXT PRIMARY KEY,
    expires_at REAL NOT NULL
);
-- Sambungan ke akun TidurKu pengguna (data tidur pribadi).
-- Yang disimpan hanya token login TidurKu yang berumur pendek, bukan password.
CREATE TABLE IF NOT EXISTS tidurku_links (
    user_id      INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    email        TEXT,
    access_token TEXT,
    expires_at   REAL NOT NULL DEFAULT 0,
    via          TEXT NOT NULL,
    linked_at    TEXT NOT NULL,
    nights       TEXT,
    fetched_at   TEXT
);
-- Kode lupa password: hanya hash yang disimpan, berlaku 30 menit, sekali pakai
CREATE TABLE IF NOT EXISTS password_resets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash  TEXT NOT NULL,
    email      TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at    TEXT,
    attempts   INTEGER NOT NULL DEFAULT 0
);
-- Kode verifikasi email: hanya hash yang disimpan
CREATE TABLE IF NOT EXISTS email_verifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    code_hash  TEXT NOT NULL,
    email      TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at    TEXT,
    attempts   INTEGER NOT NULL DEFAULT 0
);
"""


def init_db() -> None:
    path = _db_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")  # baca & tulis bersamaan tanpa saling kunci
    conn.executescript(SCHEMA)
    # Migrasi kecil untuk database lama
    cols = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
    if "city" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN city TEXT")
    if "email_verified_at" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN email_verified_at TEXT")
    med_cols = {r[1] for r in conn.execute("PRAGMA table_info(medicines)")}
    if "unit" not in med_cols:
        conn.execute("ALTER TABLE medicines ADD COLUMN unit TEXT")
    if "category" not in med_cols:
        conn.execute("ALTER TABLE medicines ADD COLUMN category TEXT")  # fisik | mental
    conn.commit()
    conn.close()

def get_db():
    """Dependency FastAPI: satu koneksi per request, selalu ditutup."""
    # FastAPI bisa membuka koneksi di satu thread dan memakainya di thread lain
    conn = sqlite3.connect(_db_path(), check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()
