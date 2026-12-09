"""Anti-corruption layer untuk API kelompok lain (Teduh dan TidurKu).

API key kelompok lain disimpan di .env server ini, tidak pernah dikirim ke aplikasi.
Semua alamat dan key bisa diganti lewat .env tanpa mengubah kode.
"""
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import httpx

USER_AGENT = "Healthify/1.0 (kelompok-healthify, K02)"
TIMEOUT_SECONDS = 10       # sesuai saran panduan Teduh
CACHE_TTL_SECONDS = 300    # simpan 5 menit, jangan panggil tiap layar dibuka
_cache: dict[tuple, tuple[float, dict]] = {}


class PartnerNotConfigured(Exception):
    """URL atau API key kelompok lain belum diisi di .env."""


class PartnerUnavailable(Exception):
    """API kelompok lain mati, lambat, atau membalas galat."""


class PartnerNoData(PartnerUnavailable):
    """Partner hidup, tetapi datanya belum cukup (TidurKu: 404 NOT_ENOUGH_DATA)."""


class ConsentRevoked(Exception):
    """Teduh membalas 403: pengguna belum/tidak lagi memberi izin."""


# Catatan setiap panggilan ke kelompok lain (bukti pemanggilan API).
# Dilihat dengan: docker compose logs core-service | grep partner=
log = logging.getLogger("healthify.partner")
log.setLevel(logging.INFO)
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(_h)


def _safe_path(url: str) -> str:
    """Alamat tanpa domain, kode pengguna disamarkan. API key tidak pernah dicatat."""
    path = re.sub(r"^https?://[^/]+", "", url)
    return re.sub(r"/users/[^/?]+", "/users/***", path)


def _error_code(resp) -> str | None:
    try:
        body = resp.json()
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    err = body.get("error")
    return body.get("code") or (err.get("code") if isinstance(err, dict) else None)


def _get(service: str, url: str, api_key: str) -> dict:
    key = (service, url)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
        log.info("partner=%s cache=hit path=%s", service, _safe_path(url))
        return hit[1]
    start = time.monotonic()
    try:
        resp = httpx.get(url, headers={"X-API-Key": api_key, "User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError as exc:
        log.warning("partner=%s status=error ms=%d path=%s error=%s", service,
                    (time.monotonic() - start) * 1000, _safe_path(url), type(exc).__name__)
        raise PartnerUnavailable(f"{service} tidak bisa dihubungi") from exc
    log.info("partner=%s status=%d ms=%d path=%s", service, resp.status_code,
             (time.monotonic() - start) * 1000, _safe_path(url))
    if resp.status_code == 403:
        raise ConsentRevoked(service)
    if resp.status_code == 404 and _error_code(resp) == "NOT_ENOUGH_DATA":
        raise PartnerNoData(service)
    if resp.status_code != 200:
        raise PartnerUnavailable(f"{service} membalas {resp.status_code}")
    try:
        data = resp.json()
    except ValueError as exc:
        raise PartnerUnavailable(f"{service} membalas bukan JSON") from exc
    _cache[key] = (time.time(), data)
    return data


def forget(service: str, url_part: str) -> None:
    for k in [k for k in _cache if k[0] == service and url_part in k[1]]:
        _cache.pop(k, None)


# ---------- Teduh (bentuk B: ringkasan per pengguna) ----------
def _teduh_conf() -> tuple[str, str]:
    base = os.getenv("TEDUH_BASE_URL", "https://teduh.stei.site/api").rstrip("/")
    key = os.getenv("TEDUH_API_KEY", "")
    if not key or key.startswith("isi-"):
        raise PartnerNotConfigured("TEDUH_API_KEY belum diisi")
    return base, key


def teduh_summary(code: str) -> dict:
    """GET /partner/users/{kode}/wellbeing-summary -> istilah Healthify."""
    base, key = _teduh_conf()
    data = _get("teduh", f"{base}/partner/users/{quote(code)}/wellbeing-summary", key)
    return {
        "average_mood_7d": data.get("averageMood7Days"),
        "latest_who5": data.get("latestWho5Score"),
        "updated_at": data.get("updatedAt"),
    }


# ---------- TidurKu (agregat anonim per kota) ----------
def _tidurku_conf() -> tuple[str, str, str]:
    base = os.getenv("TIDURKU_BASE_URL", "https://nomtan.stei.fun/api").rstrip("/")
    key = os.getenv("TIDURKU_API_KEY", "")
    # Sesuai Swagger TidurKu: agregat skor kota per tanggal. {city} dan {date} diisi otomatis.
    path = os.getenv("TIDURKU_CITY_PATH", "/public/aggregate/score?city={city}&date={date}")
    if not key or key.startswith("isi-"):
        raise PartnerNotConfigured("TIDURKU_API_KEY belum diisi")
    return base, key, path


def _first(data: dict, *names):
    for n in names:
        if data.get(n) is not None:
            return data[n]
    return None


def tidurku_city(city: str) -> dict:
    """Skor tidur rata-rata satu kota. Menerima beberapa nama field yang umum."""
    base, key, path = _tidurku_conf()
    today = datetime.now(timezone(timedelta(hours=7))).date().isoformat()  # tanggal WIB
    url = base + path.replace("{city}", quote(city)).replace("{date}", today)
    data = _get("tidurku", url, key)
    if isinstance(data.get("data"), dict):
        data = data["data"]
    return {
        "average_score": _first(data, "average_score", "averageScore", "avg_score", "score"),
        "sample_size": _first(data, "sampleSize", "users", "user_count", "sample_size", "sessions"),
        "period_days": _first(data, "period_days", "periodDays", "days"),
    }
