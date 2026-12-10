"""Healthify core service: semua endpoint ada di bawah prefix /api."""
import json
import sqlite3
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from . import catalog, domain, federation, federation_routes, partners, password_routes, pharmacy, weather
from .db import get_db, init_db
from .docs import docs_page
from .security import (
    create_token,
    current_user,
    hash_password,
    require_api_key,
    verify_password,
)

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
HORIZON_DAYS = 7
WIB = timezone(timedelta(hours=7))
SUPPORT_URL = "https://healing119.id"


def today() -> str:
    return datetime.now(WIB).date().isoformat()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


TAGS = [
    {"name": "umum", "description": "Cek apakah layanan hidup."},
    {"name": "auth", "description": "Daftar dan masuk. Login mengembalikan **token JWT** yang dipakai di tombol **Authorize** (berlaku 24 jam)."},
    {"name": "profil", "description": "Profil kesehatan: lokasi, kota, dan kerentanan (asma, alergi, ispa, flu). Lokasi wajib diisi sebelum skor risiko bisa dihitung."},
    {"name": "obat", "description": "Lemari obat pengguna: daftar obat, stok, dan catatan minum obat. Stok berkurang otomatis setiap minum obat dicatat."},
    {"name": "risiko", "description": "**Inti Healthify.** Skor risiko musiman 7 hari dari prakiraan cuaca Open-Meteo, dicocokkan dengan kerentanan dan sisa stok obat."},
    {"name": "misi", "description": "Gamifikasi: misi harian, poin daun, level, hari beruntun, dan lencana. Poin hanya dari aksi sehat dan tidak pernah dikurangi."},
    {"name": "apotek", "description": "Apotek terdekat dari **OpenStreetMap** (Overpass API, disimpan 1 jam) dan apotek favorit. Wajib menampilkan atribusi \"© kontributor OpenStreetMap\"."},
    {"name": "kondisi", "description": "Integrasi kelompok lain: mood dan WHO-5 dari **Teduh** (pengguna menempelkan Kode Teduh), skor tidur per kota dari **TidurKu**. API key mereka disimpan di server, bukan di aplikasi."},
    {"name": "akun bersama", "description": "**Login bersama Teduh, Healthify, TidurKu** (sesuai dokumen Kesepakatan Akun Bersama). Token jaminan EdDSA 120 detik, kunci publik di `/api/.well-known/jwks.json`, verifikasi email, dan atur kata sandi. Galat di bagian ini berbentuk `{\"error\": {\"code\", \"message\", \"details\"}}`."},
    {"name": "publik", "description": "Untuk **kelompok lain**. Wajib header `X-API-Key` (minta ke kelompok Healthify). Data anonim, tanpa data pengguna."},
]

DESCRIPTION = """
Layanan inti **Healthify** (kelompok Healthify, K02, II3160 × II3140).

**Cara mencoba**
1. `POST /api/auth/register` lalu `POST /api/auth/login` (akun demo: `demo@healthify.id` / `demo12345`).
2. Salin `access_token`, klik **Authorize**, tempel di kolom *HTTPBearer*.
3. Isi lokasi lewat `PUT /api/profile`, lalu coba `GET /api/readiness`.

**Format galat:** semua galat berbentuk `{"detail": "pesan"}`.

Bukan alat diagnosis. Semua data adalah data uji.
"""

app = FastAPI(
    title="Healthify API",
    version="0.2.0",
    description=DESCRIPTION,
    openapi_tags=TAGS,
    docs_url=None,
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)
router = APIRouter(prefix="/api")


# ---------- skema ----------
class ErrorOut(BaseModel):
    detail: str = Field(examples=["Pesan galat"])


def errors(*codes: int) -> dict:
    text = {
        400: "Data belum lengkap atau tidak valid",
        401: "Token/API key tidak ada, salah, atau kedaluwarsa",
        404: "Data tidak ditemukan",
        409: "Data sudah ada / ditolak aturan",
        428: "Perlu konfirmasi: kirim lagi dengan ?confirm=true",
        429: "Terlalu sering mencoba, tunggu sebentar",
        422: "Isian tidak sesuai aturan (lihat detail)",
        503: "Sumber data luar (cuaca/peta) sedang tidak tersedia",
    }
    return {c: {"model": ErrorOut, "description": text[c]} for c in codes}


class Credentials(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"email": "demo@healthify.id", "password": "demo12345"}]})
    email: str = Field(pattern=EMAIL_PATTERN, description="Email unik")
    password: str = Field(min_length=8, max_length=128, description="Minimal 8 karakter")


class TokenOut(BaseModel):
    access_token: str = Field(description="Tempel di tombol Authorize")
    token_type: str = "bearer"


class MessageOut(BaseModel):
    message: str


class ProfileIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"latitude": -6.89, "longitude": 107.61, "city": "Bandung", "vulnerabilities": ["asma", "alergi"]}]})
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    city: str | None = Field(default=None, max_length=60, description="Nama kota untuk data tidur TidurKu (opsional)")
    vulnerabilities: list[str] = Field(default_factory=list, max_length=10, description="asma, alergi, ispa, flu")


class ProfileOut(BaseModel):
    email: str
    latitude: float | None
    longitude: float | None
    city: str | None
    vulnerabilities: list[str]
    email_verified: bool = Field(False, description="Email sudah diverifikasi lewat kode/tautan")
    has_password: bool = Field(True, description="false untuk akun dari federasi yang belum mengatur kata sandi")
    points_earned: int = Field(0, description="Poin daun dari aksi ini (0 bila sudah dapat hari ini)")


class MedicineIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"name": "Salbutamol", "dose_per_intake": 1, "intakes_per_day": 2, "stock_units": 6}]})
    name: str = Field(min_length=1, max_length=100)
    unit: str | None = Field(default=None, max_length=20, description="Satuan hitung: tablet, kapsul, semprot, ml, sachet (opsional)")
    dose_per_intake: float = Field(gt=0, description="Unit tiap kali minum")
    intakes_per_day: int = Field(ge=1, le=12, description="Berapa kali sehari")
    stock_units: float = Field(ge=0, description="Total unit yang dimiliki sekarang")
    category: Literal["fisik", "mental"] | None = Field(
        default=None, description="fisik | mental. Bila kosong, diambil dari katalog; bila tidak ada di katalog, fisik")


class MedicinePatch(BaseModel):
    """Semua isian opsional: kirim yang mau diubah saja. Nama sengaja tidak bisa diubah."""
    model_config = ConfigDict(json_schema_extra={"examples": [{"stock_units": 20}, {"intakes_per_day": 2, "category": "mental"}]})
    unit: str | None = Field(default=None, max_length=20)
    dose_per_intake: float | None = Field(default=None, gt=0)
    intakes_per_day: int | None = Field(default=None, ge=1, le=12)
    stock_units: float | None = Field(default=None, ge=0)
    category: Literal["fisik", "mental"] | None = None


class MedicineOut(MedicineIn):
    id: int
    days_left: float | None = Field(description="Perkiraan stok cukup untuk berapa hari")
    effects: list[str] = Field(default_factory=list, description="kantuk | susah_tidur | pola_tidur | mood (dari katalog)")
    side_effects: list[str] = Field(default_factory=list, description="Efek umum dari label obat, bukan saran medis")
    taken_today: int = Field(0, description="Sudah dicatat minum berapa kali hari ini")


class MedicineCreated(MedicineOut):
    points_earned: int = 0

class CatalogItem(BaseModel):
    name: str = Field(examples=["Salbutamol"])
    form: str = Field(examples=["Inhaler"], description="Bentuk sediaan")
    unit: str = Field(examples=["semprot"], description="Satuan hitung untuk stok dan dosis")
    category: str = Field(examples=["fisik"], description="fisik | mental")
    effects: list[str] = Field(default_factory=list, examples=[["kantuk"]])
    side_effects: list[str] = Field(default_factory=list, examples=[["dapat menyebabkan kantuk"]])

class IntakeOut(BaseModel):
    medicine_id: int
    stock_units: float = Field(description="Sisa stok setelah dicatat")
    days_left: float | None
    taken_at: str
    taken_today: int = Field(description="Jumlah catatan minum obat ini hari ini, termasuk yang barusan")
    intakes_per_day: int
    undo_until: str = Field(description="Batas waktu tombol Batalkan")
    points_earned: int = 0


class IntakeUndoOut(BaseModel):
    medicine_id: int
    stock_units: float = Field(description="Stok setelah dikembalikan")
    days_left: float | None
    taken_today: int


class MedicineNote(BaseModel):
    medicine: str
    category: str | None
    effects: list[str]
    text: str
    related_to: str | None = Field(description="teduh | tidurku bila cocok dengan data partner; null bila info umum")


class DayOut(BaseModel):
    date: str
    humid: bool = Field(description="Kelembaban rata-rata ≥ 80%")
    rainy: bool = Field(description="Curah hujan ≥ 10 mm")


class ReadinessOut(BaseModel):
    risk_score: int = Field(description="0–100")
    risk_level: str = Field(description="rendah | sedang | tinggi")
    humid_days: int
    rainy_days: int
    stock_days_left: float | None
    stock_runs_out_on: str | None = Field(description="Tanggal stok diperkirakan habis dalam 7 hari ke depan; null bila cukup")
    days: list[DayOut] = Field(description="Kondisi per hari untuk Peta 7 hari")
    advice: str
    disclaimer: str


class QuestOut(BaseModel):
    id: str
    title: str
    subtitle: str
    points: int
    done: bool


class QuestsOut(BaseModel):
    date: str
    done_count: int
    quests: list[QuestOut]


class BadgeOut(BaseModel):
    id: str
    name: str
    earned: bool


class ProgressOut(BaseModel):
    points: int
    level: int
    title: str
    level_start: int
    next_level_at: int
    streak_days: int
    badges: list[BadgeOut]


class PharmacyOut(BaseModel):
    id: str = Field(description="ID OpenStreetMap, contoh node-123456")
    name: str
    latitude: float
    longitude: float
    distance_km: float | None
    address: str | None
    opening_hours: str | None = Field(description="Format OpenStreetMap, contoh Mo-Su 08:00-22:00; null bila tidak tercatat")
    open_24h: bool | None
    is_favorite: bool = False


class PharmacyListOut(BaseModel):
    attribution: str
    radius_m: int = Field(description="Radius yang dipakai. Lebih besar dari permintaan bila pencarian diperluas")
    items: list[PharmacyOut]
    points_earned: int = 0


class FavoriteIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"id": "node-123456", "name": "Apotek Dago", "latitude": -6.885, "longitude": 107.613,
         "address": "Jl. Ir. H. Juanda", "opening_hours": "Mo-Su 08:00-22:00"}]})
    id: str = Field(pattern=r"^(node|way|relation)-\d+$")
    name: str = Field(min_length=1, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    address: str | None = Field(default=None, max_length=200)
    opening_hours: str | None = Field(default=None, max_length=200)


class TeduhLinkIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"code": "3f2b8c1e-4a5d-4c8e-9b1a-2d3e4f5a6b7c"}]})
    code: str = Field(description="Kode Teduh (UUID) dari Teduh: Profil → Privasi & Tentang → Bagikan ke aplikasi lain")


class TeduhLinkOut(BaseModel):
    connected: bool
    verified: bool = Field(description="true bila Teduh sudah mengonfirmasi izin; false bila Teduh belum bisa dicek")


class TidurkuLoginIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"email": "kamu@contoh.com", "password": "rahasia123"}]})
    email: str = Field(min_length=3, max_length=254, description="Email akun TidurKu")
    password: str = Field(min_length=1, max_length=128, description="Password akun TidurKu (hanya diteruskan ke TidurKu, tidak disimpan)")


class TidurkuSharedIn(BaseModel):
    password: str | None = Field(None, max_length=128,
        description="Isi hanya bila TidurKu meminta password akun TidurKu (status 409 LINK_REQUIRES_PASSWORD)")


class TidurkuLinkOut(BaseModel):
    connected: bool
    email: str | None = None
    via: str = Field(description="password | akun_bersama")


class TeduhLoginIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"email": "kamu@contoh.com", "password": "rahasia123"}]})
    email: str = Field(min_length=3, max_length=254, description="Email akun Teduh")
    password: str = Field(min_length=1, max_length=128, description="Password akun Teduh (hanya dipakai sekali, tidak disimpan)")


class IntegrationsOut(BaseModel):
    teduh_connected: bool
    teduh_linked_at: str | None
    tidurku_connected: bool = Field(False, description="true bila akun TidurKu pribadi tersambung (data tidur pribadi)")
    tidurku_email: str | None = None
    tidurku_via: str | None = Field(None, description="password | akun_bersama")
    teduh_account_linked: bool = Field(False, description="true bila akun Teduh sudah tersambung lewat Akun bersama")
    city: str | None = Field(description="Kota yang dipakai untuk data TidurKu")


class TeduhPart(BaseModel):
    status: str = Field(description="connected | not_connected | consent_revoked | unavailable | not_configured")
    average_mood_7d: float | None = Field(None, description="1–5 (Berat, Sedih, Biasa, Baik, Senang)")
    mood_label: str | None = None
    latest_who5: float | None = Field(None, description="0–100")
    updated_at: str | None = None


class TidurkuPart(BaseModel):
    status: str = Field(description="ok | no_city | not_enough_data | unavailable | not_configured")
    city: str | None = None
    average_score: float | None = Field(None, description="Skor tidur rata-rata 0–100, anonim")
    sample_size: int | None = None


class TidurkuPersonalPart(BaseModel):
    status: str = Field(description="not_connected | connected | expired | unavailable")
    email: str | None = None
    nights_7d: int = Field(0, description="Jumlah hari dengan catatan tidur dalam 7 hari terakhir")
    average_minutes_7d: int | None = Field(None, description="Rata-rata lama tidur per hari (menit)")
    enough_nights_7d: int = Field(0, description="Hari dengan tidur 7 jam atau lebih")
    last_night_minutes: int | None = None
    last_night_day: str | None = None
    fetched_at: str | None = Field(None, description="Kapan data terakhir diambil dari TidurKu")


class TeduhCityPart(BaseModel):
    status: str = Field(description="ok | no_city | not_enough_data | unsupported_city | unavailable | not_configured")
    city: str | None = Field(None, description="Nama kota dari profil pengguna")
    average_mood: float | None = Field(None, description="Rata-rata mood 7 hari warga kota itu, 1–5, anonim")
    mood_label: str | None = None
    average_who5: float | None = Field(None, description="Rata-rata WHO-5 terakhir warga kota itu, 0–100")
    users: int | None = Field(None, description="Jumlah pengguna Teduh yang dihitung (minimal 5)")


class WellbeingOut(BaseModel):
    teduh: TeduhPart
    teduh_city: TeduhCityPart = Field(default_factory=lambda: TeduhCityPart(status="no_city"),
        description="Mood rata-rata warga kota pengguna dari Teduh (anonim, tanpa akun)")
    tidurku: TidurkuPart
    tidurku_personal: TidurkuPersonalPart = Field(default_factory=lambda: TidurkuPersonalPart(status="not_connected"),
        description="Data tidur pribadi dari akun TidurKu pengguna (bila disambungkan)")
    message: str = Field(description="Pesan singkat dari Kapsi, bukan diagnosis")
    show_support: bool = Field(description="true bila mood/WHO-5 rendah: tampilkan tautan bantuan")
    support_url: str
    medicine_notes: list[MedicineNote] = Field(default_factory=list,
        description="Efek obat ke tidur/mood, dicocokkan dengan data Teduh dan TidurKu")
    medicine_disclaimer: str = ""
    points_earned: int = 0


class PublicRiskOut(BaseModel):
    lat: float
    lon: float
    risk_score: int
    risk_level: str
    humid_days: int
    rainy_days: int
    horizon_days: int


class PublicPharmaciesOut(BaseModel):
    attribution: str
    radius_m: int
    items: list[PharmacyOut]


# ---------- helper ----------
def _weather_or_503(lat: float, lon: float):
    try:
        return weather.fetch_forecast(lat, lon, HORIZON_DAYS)
    except weather.WeatherUnavailable:
        raise HTTPException(503, "Data cuaca sementara tidak tersedia, coba lagi nanti")


def _pharmacies_or_503(lat: float, lon: float, radius_m: int) -> tuple[list[dict], int]:
    """(apotek, radius yang dipakai). Bila radius awal kosong, diperluas sampai 10 km."""
    try:
        return pharmacy.nearest(lat, lon, radius_m)
    except pharmacy.PharmacyUnavailable:
        raise HTTPException(503, "Data apotek (OpenStreetMap) sementara tidak tersedia, coba lagi nanti")


def record_activity(db, user_id: int, kind: str) -> int:
    """Catat aksi sehat sekali per hari. Mengembalikan poin yang baru didapat."""
    cur = db.execute(
        "INSERT OR IGNORE INTO activity_log (user_id, kind, day, points) VALUES (?, ?, ?, ?)",
        (user_id, kind, today(), domain.POINTS[kind]),
    )
    db.commit()
    return domain.POINTS[kind] if cur.rowcount else 0


def _meds(db, user_id: int) -> list[dict]:
    return [dict(r) for r in db.execute("SELECT * FROM medicines WHERE user_id = ?", (user_id,))]


def _with_days(m: dict) -> dict:
    left = domain.stock_days_left([m])
    info = catalog.info(m["name"], m.get("unit")) or {}
    return {
        **m,
        "days_left": None if left is None else round(left, 1),
        "category": m.get("category") or info.get("category") or "fisik",
        "effects": info.get("effects", []),
        "side_effects": info.get("side_effects", []),
    }


def _intakes_today(db, user_id: int, medicine_id: int) -> list[datetime]:
    """Waktu minum obat ini hari ini (WIB), terbaru dulu."""
    rows = db.execute(
        "SELECT taken_at FROM intake_logs WHERE user_id = ? AND medicine_id = ? AND taken_at LIKE ? "
        "ORDER BY taken_at DESC",
        (user_id, medicine_id, today() + "%"),
    ).fetchall()
    return [datetime.fromisoformat(r["taken_at"]) for r in rows]


def _last_intake(db, user_id: int, medicine_id: int):
    return db.execute(
        "SELECT id, taken_at FROM intake_logs WHERE user_id = ? AND medicine_id = ? "
        "ORDER BY taken_at DESC, id DESC LIMIT 1",
        (user_id, medicine_id),
    ).fetchone()


def _location(user, lat: float | None, lon: float | None) -> tuple[float, float]:
    if lat is not None and lon is not None:
        return lat, lon
    if user["latitude"] is None:
        raise HTTPException(400, "Lengkapi profil (lokasi) dulu lewat PUT /api/profile")
    return user["latitude"], user["longitude"]


# ---------- dokumentasi ----------
@app.get("/api/docs", include_in_schema=False)
def docs():
    return docs_page(app.openapi_url, "Healthify API")


# ---------- umum ----------
@router.get("/health", tags=["umum"], summary="Cek status layanan")
def health():
    return {"status": "ok"}


# ---------- identitas & akses ----------
@router.post("/auth/register", status_code=201, tags=["auth"], summary="Daftar akun baru",
             response_model=MessageOut, responses=errors(409))
def register(body: Credentials, tasks: BackgroundTasks, db=Depends(get_db)):
    email = body.email.strip().lower()
    try:
        cur = db.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (email, hash_password(body.password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email sudah terdaftar")
    # kode verifikasi email dikirim di latar belakang; pendaftaran tidak menunggu
    federation_routes.start_verification(db, cur.lastrowid, email, tasks)
    return {"message": "Pendaftaran berhasil. Kode verifikasi sudah dikirim ke email."}


@router.post("/auth/login", tags=["auth"], summary="Masuk dan dapatkan token JWT",
             response_model=TokenOut, responses=errors(401))
def login(body: Credentials, db=Depends(get_db)):
    row = db.execute("SELECT * FROM users WHERE email = ?", (body.email.strip().lower(),)).fetchone()
    # akun yang lahir lewat federasi belum punya kata sandi: verify_password menolak
    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "Email atau password salah")
    return {"access_token": create_token(row["id"]), "token_type": "bearer"}


# ---------- profil kesehatan ----------
def _profile_out(user, points: int = 0) -> dict:
    return {
        "email": user["email"],
        "latitude": user["latitude"],
        "longitude": user["longitude"],
        "city": user["city"],
        "vulnerabilities": json.loads(user["vulnerabilities"]),
        "email_verified": user["email_verified_at"] is not None,
        "has_password": bool(user["password_hash"]),
        "points_earned": points,
    }


@router.get("/profile", tags=["profil"], summary="Lihat profil kesehatan",
            response_model=ProfileOut, responses=errors(401))
def get_profile(user=Depends(current_user)):
    return _profile_out(user)


@router.put("/profile", tags=["profil"], summary="Simpan lokasi, kota, dan kerentanan",
            description="Pertama kali lokasi diisi, pengguna mendapat poin misi *Lengkapi profil*.",
            response_model=ProfileOut, responses=errors(401))
def put_profile(body: ProfileIn, user=Depends(current_user), db=Depends(get_db)):
    first_time = user["latitude"] is None
    db.execute(
        "UPDATE users SET latitude=?, longitude=?, city=?, vulnerabilities=? WHERE id=?",
        (body.latitude, body.longitude, body.city, json.dumps(body.vulnerabilities), user["id"]),
    )
    db.commit()
    points = record_activity(db, user["id"], "profile_complete") if first_time else 0
    row = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return _profile_out(row, points)


# ---------- manajemen obat ----------
@router.get("/medicines", tags=["obat"], summary="Daftar obat di lemari",
            response_model=list[MedicineOut], responses=errors(401))
def list_medicines(user=Depends(current_user), db=Depends(get_db)):
    return [{**_with_days(m), "taken_today": len(_intakes_today(db, user["id"], m["id"]))}
            for m in _meds(db, user["id"])]


@router.post("/medicines", status_code=201, tags=["obat"], summary="Tambah obat",
             response_model=MedicineCreated, responses=errors(401))
def add_medicine(body: MedicineIn, user=Depends(current_user), db=Depends(get_db)):
    info = catalog.info(body.name, body.unit) or {}
    category = body.category or info.get("category") or "fisik"
    cur = db.execute(
        "INSERT INTO medicines (user_id, name, unit, dose_per_intake, intakes_per_day, stock_units, category) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user["id"], body.name, body.unit, body.dose_per_intake, body.intakes_per_day, body.stock_units, category),
    )
    db.commit()
    points = record_activity(db, user["id"], "medicine_added")
    return {**_with_days({"id": cur.lastrowid, **body.model_dump(), "category": category}), "points_earned": points}

@router.patch("/medicines/{medicine_id}", tags=["obat"], summary="Ubah obat (stok, dosis, jadwal, kategori)",
              description="Kirim isian yang mau diubah saja, misalnya `{\"stock_units\": 20}` setelah membeli obat lagi. "
                          "Nama obat tidak bisa diubah (obat lain = tambah baru). Riwayat minum obat tetap tersimpan.",
              response_model=MedicineOut, responses=errors(400, 401, 404, 422))
def update_medicine(medicine_id: int, body: MedicinePatch, user=Depends(current_user), db=Depends(get_db)):
    row = db.execute(
        "SELECT * FROM medicines WHERE id = ? AND user_id = ?", (medicine_id, user["id"])
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Obat tidak ditemukan")
    changes = body.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(400, "Tidak ada isian yang diubah")
    sets = ", ".join(f"{k} = ?" for k in changes)  # nama kolom hanya dari MedicinePatch, aman
    db.execute(f"UPDATE medicines SET {sets} WHERE id = ?", (*changes.values(), medicine_id))
    db.commit()
    med = dict(db.execute("SELECT * FROM medicines WHERE id = ?", (medicine_id,)).fetchone())
    return {**_with_days(med), "taken_today": len(_intakes_today(db, user["id"], medicine_id))}


@router.get("/medicine-catalog", tags=["obat"], summary="Cari nama obat",
            description="Untuk dropdown di form Tambah obat. Berisi nama, bentuk, satuan, kategori (fisik/mental), "
                        "dan efek umum ke tidur/mood dari label obat. Tidak ada dosis anjuran.",
            response_model=list[CatalogItem], responses=errors(401))
def medicine_catalog(
    q: str = Query(min_length=1, max_length=50, examples=["salb"]),
    limit: int = Query(8, ge=1, le=20),
    _user=Depends(current_user),
):
    return catalog.search(q, limit)

@router.delete("/medicines/{medicine_id}", status_code=204, tags=["obat"], summary="Hapus obat",
               responses=errors(401, 404))
def delete_medicine(medicine_id: int, user=Depends(current_user), db=Depends(get_db)):
    cur = db.execute(
        "DELETE FROM medicines WHERE id = ? AND user_id = ?", (medicine_id, user["id"])
    )
    db.commit()
    if cur.rowcount == 0:
        raise HTTPException(404, "Obat tidak ditemukan")
    return Response(status_code=204)


@router.post("/medicines/{medicine_id}/intakes", status_code=201, tags=["obat"],
             summary="Catat minum obat",
             description=(
                 "Mengurangi stok sebanyak satu dosis (tidak bisa di bawah 0) dan menyelesaikan misi *Catat minum obat*.\n\n"
                 "**Pengaman salah pencet:**\n"
                 "- **409** bila catatan hari ini sudah sama dengan jadwal (`intakes_per_day`). Ditolak walau `confirm=true`.\n"
                 "- **428** bila jarak dari catatan terakhir terlalu dekat (setengah jarak ideal, misalnya 4 jam untuk 3x sehari). "
                 "Kirim ulang dengan `?confirm=true` bila memang sudah diminum.\n"
                 "- Catatan bisa dibatalkan lewat `DELETE .../intakes/last` maksimal 10 menit setelah dicatat.\n\n"
                 "Batas memakai jadwal yang diisi pengguna dari resep/label, bukan dosis maksimal medis."
             ),
             response_model=IntakeOut, responses=errors(401, 404, 409, 428))
def log_intake(
    medicine_id: int,
    confirm: bool = Query(False, description="true = tetap catat walau jaraknya dekat dari catatan terakhir"),
    user=Depends(current_user),
    db=Depends(get_db),
):
    row = db.execute(
        "SELECT * FROM medicines WHERE id = ? AND user_id = ?", (medicine_id, user["id"])
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Obat tidak ditemukan")
    now = datetime.now(WIB)
    taken = _intakes_today(db, user["id"], medicine_id)
    last = _last_intake(db, user["id"], medicine_id)
    hours_since = (now - datetime.fromisoformat(last["taken_at"])).total_seconds() / 3600 if last else None
    check = domain.intake_check(taken_today=len(taken), intakes_per_day=row["intakes_per_day"],
                                hours_since_last=hours_since)
    if check == "limit":
        raise HTTPException(409, (
            f"Kamu sudah mencatat {row['name']} {len(taken)} dari {row['intakes_per_day']} kali hari ini. "
            "Kalau jadwal dari dokter berbeda, ubah jadwalnya lewat tombol Edit."
        ))
    if check == "too_soon" and not confirm:
        minutes = round(hours_since * 60)
        ago = f"{minutes} menit" if minutes < 60 else f"{round(hours_since, 1):g} jam"
        raise HTTPException(428, (
            f"Kamu baru mencatat {row['name']} {ago} lalu. Yakin sudah minum lagi?"
        ))
    stock = max(0.0, row["stock_units"] - row["dose_per_intake"])
    taken_at = now.isoformat(timespec="seconds")
    db.execute("UPDATE medicines SET stock_units = ? WHERE id = ?", (stock, medicine_id))
    db.execute(
        "INSERT INTO intake_logs (user_id, medicine_id, taken_at) VALUES (?, ?, ?)",
        (user["id"], medicine_id, taken_at),
    )
    db.commit()
    med = _with_days({**dict(row), "stock_units": stock})
    return {
        "medicine_id": medicine_id,
        "stock_units": stock,
        "days_left": med["days_left"],
        "taken_at": taken_at,
        "taken_today": len(taken) + 1,
        "intakes_per_day": row["intakes_per_day"],
        "undo_until": (now + timedelta(minutes=domain.UNDO_WINDOW_MINUTES)).isoformat(timespec="seconds"),
        "points_earned": record_activity(db, user["id"], "intake"),
    }


@router.delete("/medicines/{medicine_id}/intakes/last", tags=["obat"], summary="Batalkan catatan minum obat terakhir",
               description="Untuk salah pencet. Menghapus catatan terakhir dan mengembalikan stok, "
                           "maksimal 10 menit setelah dicatat. Poin yang sudah didapat tidak dikurangi.",
               response_model=IntakeUndoOut, responses=errors(401, 404, 409))
def undo_intake(medicine_id: int, user=Depends(current_user), db=Depends(get_db)):
    row = db.execute(
        "SELECT * FROM medicines WHERE id = ? AND user_id = ?", (medicine_id, user["id"])
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Obat tidak ditemukan")
    last = _last_intake(db, user["id"], medicine_id)
    if last is None:
        raise HTTPException(404, "Belum ada catatan minum obat ini")
    age = datetime.now(WIB) - datetime.fromisoformat(last["taken_at"])
    if age > timedelta(minutes=domain.UNDO_WINDOW_MINUTES):
        raise HTTPException(409, f"Catatan hanya bisa dibatalkan maksimal {domain.UNDO_WINDOW_MINUTES} menit setelah dicatat")
    stock = row["stock_units"] + row["dose_per_intake"]
    db.execute("DELETE FROM intake_logs WHERE id = ?", (last["id"],))
    db.execute("UPDATE medicines SET stock_units = ? WHERE id = ?", (stock, medicine_id))
    db.commit()
    med = _with_days({**dict(row), "stock_units": stock})
    return {
        "medicine_id": medicine_id,
        "stock_units": stock,
        "days_left": med["days_left"],
        "taken_today": len(_intakes_today(db, user["id"], medicine_id)),
    }


# ---------- risiko musiman (inti) ----------
@router.get("/readiness", tags=["risiko"], summary="Skor risiko 7 hari + kesiapan stok",
            response_model=ReadinessOut, responses=errors(400, 401, 503))
def readiness(user=Depends(current_user), db=Depends(get_db)):
    """Skor risiko pengguna, kondisi per hari, dan saran kesiapan stok (butuh JWT)."""
    if user["latitude"] is None:
        raise HTTPException(400, "Lengkapi profil (lokasi) dulu lewat PUT /api/profile")
    days = _weather_or_503(user["latitude"], user["longitude"])
    vulns = json.loads(user["vulnerabilities"])
    score = domain.risk_score(days, vulns)
    level = domain.risk_level(score)
    days_left = domain.stock_days_left(_meds(db, user["id"]))
    return {
        "risk_score": score,
        "risk_level": level,
        "humid_days": sum(d.is_humid for d in days),
        "rainy_days": sum(d.is_rainy for d in days),
        "stock_days_left": None if days_left is None else round(days_left, 1),
        "stock_runs_out_on": domain.stock_runout_date(days, days_left),
        "days": domain.day_summary(days),
        "advice": domain.readiness_advice(level, days_left, HORIZON_DAYS),
        "disclaimer": "Bukan diagnosis; bukan pengganti saran tenaga medis.",
    }


# ---------- misi & poin ----------
def _activity(db, user_id: int) -> list[sqlite3.Row]:
    return db.execute("SELECT kind, day, points FROM activity_log WHERE user_id = ?", (user_id,)).fetchall()


@router.get("/quests/today", tags=["misi"], summary="Misi hari ini",
            description="Disusun dari kondisi pengguna (paling banyak 3). Misi selesai otomatis saat aksinya dilakukan.",
            response_model=QuestsOut, responses=errors(401))
def quests_today(user=Depends(current_user), db=Depends(get_db)):
    meds = _meds(db, user["id"])
    t = today()
    done = {r["kind"] for r in _activity(db, user["id"]) if r["day"] == t}
    quests = domain.daily_quests(
        done_today=done,
        has_location=user["latitude"] is not None,
        has_medicines=bool(meds),
        stock_left=domain.stock_days_left(meds),
    )
    return {"date": t, "done_count": sum(q["done"] for q in quests), "quests": quests}


@router.get("/progress", tags=["misi"], summary="Poin, level, hari beruntun, dan lencana",
            response_model=ProgressOut, responses=errors(401))
def progress(user=Depends(current_user), db=Depends(get_db)):
    rows = _activity(db, user["id"])
    active = {r["day"] for r in rows}
    linked = db.execute(
        "SELECT teduh_code FROM integrations WHERE user_id = ?", (user["id"],)
    ).fetchone()
    return {
        **domain.level_info(sum(r["points"] for r in rows)),
        "streak_days": domain.streak_days(active, today()),
        "badges": domain.badges(
            longest=domain.longest_streak(active),
            has_location=user["latitude"] is not None,
            stock_left=domain.stock_days_left(_meds(db, user["id"])),
            teduh_linked=bool(linked and linked["teduh_code"]),
        ),
    }


# ---------- apotek ----------
def _favorite_ids(db, user_id: int) -> set[str]:
    return {r["pharmacy_id"] for r in db.execute(
        "SELECT pharmacy_id FROM pharmacy_favorites WHERE user_id = ?", (user_id,))}


@router.get("/pharmacies/nearby", tags=["apotek"], summary="Apotek terdekat",
            description="Memakai lokasi profil, atau `lat`/`lon` bila diisi. Hasil diurutkan dari yang terdekat (maks 20). "
                        "Bila tidak ada apotek dalam radius, pencarian diperluas sampai 10 km dan `radius_m` berisi radius yang dipakai.",
            response_model=PharmacyListOut, responses=errors(400, 401, 503))
def pharmacies_nearby(
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    radius_m: int = Query(3000, ge=500, le=10000, description="Radius pencarian dalam meter"),
    user=Depends(current_user),
    db=Depends(get_db),
):
    la, lo = _location(user, lat, lon)
    items, used = _pharmacies_or_503(la, lo, radius_m)
    favs = _favorite_ids(db, user["id"])
    return {
        "attribution": pharmacy.ATTRIBUTION,
        "radius_m": used,
        "items": [{**p, "is_favorite": p["id"] in favs} for p in items],
        "points_earned": record_activity(db, user["id"], "pharmacy_check"),
    }


@router.get("/pharmacies/favorites", tags=["apotek"], summary="Daftar apotek favorit",
            description="Tetap bisa dibuka walau OpenStreetMap sedang tidak merespons.",
            response_model=list[PharmacyOut], responses=errors(401))
def list_favorites(user=Depends(current_user), db=Depends(get_db)):
    rows = db.execute(
        "SELECT * FROM pharmacy_favorites WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)
    ).fetchall()
    out = []
    for r in rows:
        dist = None
        if user["latitude"] is not None:
            dist = round(pharmacy.distance_km(user["latitude"], user["longitude"], r["latitude"], r["longitude"]), 2)
        out.append({
            "id": r["pharmacy_id"], "name": r["name"], "latitude": r["latitude"], "longitude": r["longitude"],
            "distance_km": dist, "address": r["address"], "opening_hours": r["opening_hours"],
            "open_24h": True if r["opening_hours"] == "24/7" else None, "is_favorite": True,
        })
    return out


@router.post("/pharmacies/favorites", status_code=201, tags=["apotek"], summary="Simpan apotek favorit",
             description="Kirim data apotek dari `GET /api/pharmacies/nearby`. Menyimpan ulang apotek yang sama tidak membuat duplikat.",
             response_model=MessageOut, responses=errors(401))
def add_favorite(body: FavoriteIn, user=Depends(current_user), db=Depends(get_db)):
    db.execute(
        "INSERT OR REPLACE INTO pharmacy_favorites "
        "(user_id, pharmacy_id, name, latitude, longitude, address, opening_hours, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (user["id"], body.id, body.name, body.latitude, body.longitude, body.address,
         body.opening_hours, datetime.now(WIB).isoformat(timespec="seconds")),
    )
    db.commit()
    return {"message": "Apotek disimpan ke favorit"}


@router.delete("/pharmacies/favorites/{pharmacy_id}", status_code=204, tags=["apotek"],
               summary="Hapus apotek favorit", responses=errors(401, 404))
def delete_favorite(pharmacy_id: str, user=Depends(current_user), db=Depends(get_db)):
    cur = db.execute(
        "DELETE FROM pharmacy_favorites WHERE user_id = ? AND pharmacy_id = ?", (user["id"], pharmacy_id)
    )
    db.commit()
    if cur.rowcount == 0:
        raise HTTPException(404, "Apotek favorit tidak ditemukan")
    return Response(status_code=204)


# ---------- kondisi: Teduh + TidurKu ----------
def _teduh_code(db, user_id: int) -> str | None:
    row = db.execute("SELECT teduh_code FROM integrations WHERE user_id = ?", (user_id,)).fetchone()
    return row["teduh_code"] if row else None


@router.get("/integrations", tags=["kondisi"], summary="Status aplikasi terhubung",
            response_model=IntegrationsOut, responses=errors(401))
def integrations(user=Depends(current_user), db=Depends(get_db)):
    row = db.execute("SELECT * FROM integrations WHERE user_id = ?", (user["id"],)).fetchone()
    return {
        "teduh_connected": bool(row and row["teduh_code"]),
        "teduh_linked_at": row["teduh_linked_at"] if row and row["teduh_code"] else None,
        **_tidurku_link_status(db, user["id"]),
        "teduh_account_linked": _teduh_sub(db, user["id"]) is not None,
        "city": user["city"],
    }


@router.put("/integrations/teduh", tags=["kondisi"], summary="Hubungkan Teduh dengan Kode Teduh",
            description="Kode dicek ke Teduh bila memungkinkan. Bila Teduh menjawab belum ada izin, kode ditolak (400).",
            response_model=TeduhLinkOut, responses=errors(400, 401))
def link_teduh(body: TeduhLinkIn, user=Depends(current_user), db=Depends(get_db)):
    try:
        code = str(uuid.UUID(body.code.strip()))
    except ValueError:
        raise HTTPException(400, "Kode Teduh harus berbentuk UUID, contoh 3f2b8c1e-4a5d-4c8e-9b1a-2d3e4f5a6b7c")
    return _save_teduh_code(db, user["id"], code)


NO_CONSENT_MSG = "Akun Teduh ditemukan, tapi belum memberi izin untuk Healthify. Buka Teduh, izinkan Healthify, lalu coba lagi"


def _save_teduh_code(db, user_id: int, code: str, no_consent_msg: str = "Kode belum diberi izin untuk Healthify di aplikasi Teduh") -> dict:
    """Cek izin ke Teduh bila bisa, lalu simpan Kode Teduh."""
    verified = False
    try:
        partners.teduh_summary(code)
        verified = True
    except partners.ConsentRevoked:
        raise HTTPException(400, no_consent_msg)
    except (partners.PartnerNotConfigured, partners.PartnerUnavailable):
        pass  # simpan dulu, dicek lagi saat GET /api/wellbeing
    db.execute(
        "INSERT INTO integrations (user_id, teduh_code, teduh_linked_at) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET teduh_code = excluded.teduh_code, teduh_linked_at = excluded.teduh_linked_at",
        (user_id, code, datetime.now(WIB).isoformat(timespec="seconds")),
    )
    db.commit()
    return {"connected": True, "verified": verified}


def _teduh_sub(db, user_id: int) -> str | None:
    """Id akun Teduh bila akun ini sudah tersambung ke Teduh lewat Akun bersama."""
    row = db.execute("SELECT sub FROM identity_links WHERE user_id = ? AND iss = 'teduh'", (user_id,)).fetchone()
    return row["sub"] if row else None


@router.post("/integrations/teduh/login", tags=["kondisi"], summary="Hubungkan Teduh dengan email dan password Teduh",
             description=(
                 "Healthify masuk ke Teduh sekali untuk mencari Kode Teduh milikmu, lalu menyimpannya. "
                 "Password dan token Teduh tidak disimpan. Izin untuk Healthify tetap harus dinyalakan di aplikasi Teduh. "
                 "Batas: 10 percobaan per menit."
             ),
             response_model=TeduhLinkOut, responses=errors(400, 401, 429, 503))
def link_teduh_login(body: TeduhLoginIn, user=Depends(current_user), db=Depends(get_db)):
    try:
        federation.check_rate(f"teduh-login:{user['id']}")
    except federation.FederationError:
        raise HTTPException(429, "Terlalu sering mencoba, tunggu sebentar")
    try:
        code = partners.teduh_login(body.email.strip(), body.password)
    except partners.TeduhLoginFailed:
        raise HTTPException(400, "Email atau password Teduh salah")
    except partners.PartnerUnavailable:
        raise HTTPException(503, "Teduh sedang tidak bisa dihubungi, coba lagi nanti")
    return _save_teduh_code(db, user["id"], code, NO_CONSENT_MSG)


@router.post("/integrations/teduh/akun-bersama", tags=["kondisi"], summary="Hubungkan Teduh lewat Akun bersama",
             description="Memakai akun Teduh yang sudah tersambung lewat Akun bersama, tanpa kode dan tanpa password.",
             response_model=TeduhLinkOut, responses=errors(400, 401))
def link_teduh_federated(user=Depends(current_user), db=Depends(get_db)):
    sub = _teduh_sub(db, user["id"])
    if not sub:
        raise HTTPException(400, "Akun Teduh belum tersambung lewat Akun bersama")
    return _save_teduh_code(db, user["id"], sub, NO_CONSENT_MSG)


@router.delete("/integrations/teduh", status_code=204, tags=["kondisi"], summary="Putuskan Teduh",
               description="Menghapus Kode Teduh dan data Teduh yang tersimpan sementara.", responses=errors(401))
def unlink_teduh(user=Depends(current_user), db=Depends(get_db)):
    code = _teduh_code(db, user["id"])
    db.execute("UPDATE integrations SET teduh_code = NULL, teduh_linked_at = NULL WHERE user_id = ?", (user["id"],))
    db.commit()
    if code:
        partners.forget("teduh", code)
    return Response(status_code=204)


def _teduh_city_part(city: str | None) -> dict:
    """Mood rata-rata warga satu kota dari Teduh. Anonim, tidak butuh akun Teduh."""
    if not city:
        return {"status": "no_city"}
    try:
        c = partners.teduh_city(city)
    except partners.CityNotSupported:
        return {"status": "unsupported_city", "city": city}
    except partners.PartnerNotConfigured:
        return {"status": "not_configured", "city": city}
    except (partners.PartnerUnavailable, partners.ConsentRevoked):
        return {"status": "unavailable", "city": city}
    if not c["available"]:
        return {"status": "not_enough_data", "city": c["name"]}
    return {"status": "ok", "city": c["name"], "average_mood": c["average_mood"],
            "mood_label": domain.mood_label(c["average_mood"]), "average_who5": c["average_who5"], "users": c["users"]}


# ---------- TidurKu pribadi ----------
TIDURKU_FRESH_SECONDS = 300  # data tidur dipakai ulang 5 menit sebelum diambil lagi


def _tidurku_row(db, user_id: int):
    return db.execute("SELECT * FROM tidurku_links WHERE user_id = ?", (user_id,)).fetchone()


def _tidurku_link_status(db, user_id: int) -> dict:
    row = _tidurku_row(db, user_id)
    return {"tidurku_connected": row is not None, "tidurku_email": row["email"] if row else None,
            "tidurku_via": row["via"] if row else None}


def _save_tidurku(db, user_id: int, session: dict, via: str) -> None:
    now = datetime.now(WIB).isoformat(timespec="seconds")
    db.execute(
        "INSERT INTO tidurku_links (user_id, email, access_token, expires_at, via, linked_at) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET email = excluded.email, access_token = excluded.access_token, "
        "expires_at = excluded.expires_at, via = excluded.via, linked_at = excluded.linked_at, nights = NULL, fetched_at = NULL",
        (user_id, session["email"], session["token"], time.time() + session["expires_in"] - 60, via, now),
    )
    db.commit()


def _tidurku_federated_session(db, user, password: str | None = None) -> dict:
    """Masuk ke TidurKu dengan token jaminan Healthify (akun bersama)."""
    token = federation.issue_token(user["id"], user["email"], user["email_verified_at"] is not None, "tidurku")
    return partners.tidurku_federated(token, password, user["email"])


def _rate_or_429(key: str) -> None:
    try:
        federation.check_rate(key)
    except federation.FederationError:
        raise HTTPException(429, "Terlalu sering mencoba, tunggu sebentar")


@router.post("/integrations/tidurku/login", tags=["kondisi"], summary="Sambungkan akun TidurKu (email dan password)",
             description=(
                 "Healthify masuk ke akun TidurKu milik pengguna untuk membaca catatan tidurnya sendiri "
                 "(`GET /sleep-sessions` TidurKu). Password hanya diteruskan ke TidurKu dan tidak disimpan. "
                 "Yang disimpan hanya token login TidurKu yang berumur pendek. Batas: 10 percobaan per menit."
             ),
             response_model=TidurkuLinkOut, responses=errors(400, 401, 429, 503))
def link_tidurku_login(body: TidurkuLoginIn, user=Depends(current_user), db=Depends(get_db)):
    _rate_or_429(f"tidurku-login:{user['id']}")
    try:
        session = partners.tidurku_login(body.email.strip().lower(), body.password)
    except partners.TidurkuLoginFailed:
        raise HTTPException(400, "Email atau password TidurKu salah")
    except partners.PartnerUnavailable:
        raise HTTPException(503, "TidurKu sedang tidak bisa dihubungi, coba lagi nanti")
    _save_tidurku(db, user["id"], session, "password")
    return {"connected": True, "email": session["email"], "via": "password"}


@router.post("/integrations/tidurku/akun-bersama", tags=["kondisi"], summary="Sambungkan akun TidurKu lewat Akun bersama",
             description=(
                 "Healthify menerbitkan token jaminan untuk TidurKu lalu memanggil `POST /auth/federated` TidurKu. "
                 "Menekan tombol ini sekaligus memberi izin Akun bersama untuk TidurKu. Bila TidurKu menjawab "
                 "`LINK_REQUIRES_PASSWORD`, endpoint ini membalas 409: kirim lagi dengan `password` akun TidurKu. "
                 "Selama izin ini ada, Healthify masuk ulang ke TidurKu sendiri saat tokennya habis."
             ),
             response_model=TidurkuLinkOut, responses=errors(400, 401, 409, 429, 503))
def link_tidurku_shared(body: TidurkuSharedIn | None = None, user=Depends(current_user), db=Depends(get_db)):
    _rate_or_429(f"tidurku-login:{user['id']}")
    db.execute("INSERT OR IGNORE INTO federation_consents (user_id, audience, created_at) VALUES (?, 'tidurku', ?)",
               (user["id"], datetime.now(WIB).isoformat(timespec="seconds")))
    db.commit()
    password = body.password if body else None
    try:
        session = _tidurku_federated_session(db, user, password)
    except federation.FederationError:
        raise HTTPException(503, "Akun bersama Healthify belum diatur di server")
    except partners.TidurkuNeedsPassword:
        raise HTTPException(409, "TidurKu minta password akun TidurKu sekali untuk menyambungkan")
    except partners.TidurkuLoginFailed:
        raise HTTPException(400, "Password TidurKu salah" if password else "TidurKu menolak akun bersama ini")
    except partners.PartnerUnavailable:
        raise HTTPException(503, "TidurKu belum bisa dihubungi untuk akun bersama, coba lagi nanti")
    _save_tidurku(db, user["id"], session, "akun_bersama")
    return {"connected": True, "email": session["email"], "via": "akun_bersama"}


@router.delete("/integrations/tidurku", status_code=204, tags=["kondisi"], summary="Putuskan akun TidurKu",
               description="Menghapus token TidurKu dan data tidur yang tersimpan. Data per kota tetap tampil.",
               responses=errors(401))
def unlink_tidurku(user=Depends(current_user), db=Depends(get_db)):
    db.execute("DELETE FROM tidurku_links WHERE user_id = ?", (user["id"],))
    db.commit()
    return Response(status_code=204)


def _tidurku_personal(db, user) -> dict:
    row = _tidurku_row(db, user["id"])
    if row is None:
        return {"status": "not_connected"}
    nights = json.loads(row["nights"]) if row["nights"] else None
    fetched_at = row["fetched_at"]

    def result(status: str) -> dict:
        base = {"status": status, "email": row["email"], "fetched_at": fetched_at}
        return {**base, **domain.sleep_summary(nights, today())} if nights is not None else base

    fresh = fetched_at and (datetime.now(WIB) - datetime.fromisoformat(fetched_at)).total_seconds() < TIDURKU_FRESH_SECONDS
    if fresh:
        return result("connected")
    token, expires_at = row["access_token"], row["expires_at"]
    # token habis: lewat akun bersama Healthify bisa masuk ulang sendiri
    if (not token or time.time() >= expires_at) and row["via"] == "akun_bersama":
        consent = db.execute("SELECT 1 FROM federation_consents WHERE user_id = ? AND audience = 'tidurku'",
                             (user["id"],)).fetchone()
        if consent:
            try:
                session = _tidurku_federated_session(db, user)
                token, expires_at = session["token"], time.time() + session["expires_in"] - 60
                db.execute("UPDATE tidurku_links SET access_token = ?, expires_at = ? WHERE user_id = ?",
                           (token, expires_at, user["id"]))
                db.commit()
            except (federation.FederationError, partners.TidurkuNeedsPassword, partners.TidurkuLoginFailed,
                    partners.PartnerUnavailable):
                pass
    if not token or time.time() >= expires_at:
        return result("expired")
    try:
        nights = partners.tidurku_sleep(token, today=today())
    except partners.TidurkuTokenExpired:
        db.execute("UPDATE tidurku_links SET expires_at = 0 WHERE user_id = ?", (user["id"],))
        db.commit()
        return result("expired")
    except partners.PartnerUnavailable:
        return result("unavailable")
    fetched_at = datetime.now(WIB).isoformat(timespec="seconds")
    db.execute("UPDATE tidurku_links SET nights = ?, fetched_at = ? WHERE user_id = ?",
               (json.dumps(nights), fetched_at, user["id"]))
    db.commit()
    return result("connected")


@router.get("/wellbeing", tags=["kondisi"], summary="Kondisi minggu ini (Teduh + TidurKu)",
            description=(
                "Menggabungkan mood 7 hari dan WHO-5 dari Teduh dengan skor tidur kota dari TidurKu. "
                "Bila salah satu API mati, bagian itu berstatus `unavailable` dan bagian lain tetap tampil. "
                "Bila Teduh menjawab 403, Kode Teduh dihapus (status `consent_revoked`). "
                "`medicine_notes` mencocokkan efek obat pengguna (kantuk, sulit tidur, mood) dengan data kedua partner. "
                "Bila akun TidurKu pengguna tersambung, yang dipakai adalah rata-rata tidurnya sendiri (kurang dari 6 jam dianggap kurang)."
            ),
            response_model=WellbeingOut, responses=errors(401))
def wellbeing(user=Depends(current_user), db=Depends(get_db)):
    # Teduh
    code = _teduh_code(db, user["id"])
    teduh = {"status": "not_connected"}
    if code:
        try:
            s = partners.teduh_summary(code)
            teduh = {"status": "connected", **s, "mood_label": domain.mood_label(s["average_mood_7d"])}
        except partners.ConsentRevoked:
            db.execute("UPDATE integrations SET teduh_code = NULL, teduh_linked_at = NULL WHERE user_id = ?", (user["id"],))
            db.commit()
            partners.forget("teduh", code)
            teduh = {"status": "consent_revoked"}
        except partners.PartnerNotConfigured:
            teduh = {"status": "not_configured"}
        except partners.PartnerUnavailable:
            teduh = {"status": "unavailable"}
    # TidurKu
    city = user["city"]
    tidurku = {"status": "no_city", "city": city}
    if city:
        try:
            t = partners.tidurku_city(city)
            tidurku = {"status": "ok" if t["average_score"] is not None else "not_enough_data", "city": city,
                       "average_score": t["average_score"], "sample_size": t["sample_size"]}
        except partners.PartnerNotConfigured:
            tidurku = {"status": "not_configured", "city": city}
        except partners.PartnerNoData:
            tidurku = {"status": "not_enough_data", "city": city}
        except (partners.PartnerUnavailable, partners.ConsentRevoked):
            tidurku = {"status": "unavailable", "city": city}

    mood, who5 = teduh.get("average_mood_7d"), teduh.get("latest_who5")
    meds = [_with_days(m) for m in _meds(db, user["id"])]
    personal = _tidurku_personal(db, user)
    return {
        "teduh": teduh,
        "teduh_city": _teduh_city_part(city),
        "tidurku": tidurku,
        "tidurku_personal": personal,
        "message": domain.wellbeing_message(mood, tidurku.get("average_score")),
        "show_support": domain.needs_support(mood, who5),
        "support_url": SUPPORT_URL,
        "medicine_notes": domain.medicine_notes(meds, mood, tidurku.get("average_score"),
                                                personal.get("average_minutes_7d")),
        "medicine_disclaimer": domain.MEDICINE_DISCLAIMER,
        "points_earned": record_activity(db, user["id"], "wellbeing_check"),
    }


# ---------- untuk kelompok lain ----------
@router.get("/public/risk", tags=["publik"], summary="Skor risiko per lokasi",
            response_model=PublicRiskOut, responses=errors(401, 503))
def public_risk(
    lat: float = Query(ge=-90, le=90, examples=[-6.89]),
    lon: float = Query(ge=-180, le=180, examples=[107.61]),
    _key: str = Depends(require_api_key),
):
    """Skor risiko 7 hari untuk satu koordinat, tanpa data pengguna (butuh header X-API-Key)."""
    days = _weather_or_503(lat, lon)
    score = domain.risk_score(days, [])
    return {
        "lat": lat,
        "lon": lon,
        "risk_score": score,
        "risk_level": domain.risk_level(score),
        "humid_days": sum(d.is_humid for d in days),
        "rainy_days": sum(d.is_rainy for d in days),
        "horizon_days": HORIZON_DAYS,
    }


@router.get("/public/pharmacies", tags=["publik"], summary="Apotek terdekat dari satu koordinat",
            response_model=PublicPharmaciesOut, responses=errors(401, 503))
def public_pharmacies(
    lat: float = Query(ge=-90, le=90, examples=[-6.89]),
    lon: float = Query(ge=-180, le=180, examples=[107.61]),
    radius_m: int = Query(3000, ge=500, le=10000),
    _key: str = Depends(require_api_key),
):
    """Data apotek OpenStreetMap untuk kelompok lain (butuh header X-API-Key). Tampilkan atribusinya."""
    items, used = _pharmacies_or_503(lat, lon, radius_m)
    return {"attribution": pharmacy.ATTRIBUTION, "radius_m": used, "items": items}


app.include_router(router)
app.include_router(federation_routes.router)
app.include_router(password_routes.router)
