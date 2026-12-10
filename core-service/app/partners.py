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


# Daftar id kota Teduh (sama dengan CITIES di Teduh). Kota lain tidak punya indeks.
TEDUH_CITIES = {
    "bandung", "jatinangor", "jakarta", "bogor", "depok", "cirebon", "semarang",
    "yogyakarta", "surabaya", "malang", "denpasar", "medan",
}


class CityNotSupported(Exception):
    """Kota ini tidak ada di daftar kota partner."""


def teduh_city_id(city: str) -> str:
    """"Kota Bandung" / "bandung " -> "bandung"."""
    c = city.strip().lower()
    for prefix in ("kota ", "kabupaten ", "kab. "):
        if c.startswith(prefix):
            c = c[len(prefix):]
    return re.sub(r"[^a-z]", "", c)


def teduh_city(city: str, days: int = 7) -> dict:
    """GET /partner/wellbeing-index?city=&days= -> rata-rata mood dan WHO-5 satu kota (anonim, minimal 5 pengguna)."""
    base, key = _teduh_conf()
    city_id = teduh_city_id(city)
    if city_id not in TEDUH_CITIES:
        raise CityNotSupported(city)
    data = _get("teduh", f"{base}/partner/wellbeing-index?city={quote(city_id)}&days={days}", key)
    return {
        "available": bool(data.get("available")),
        "name": data.get("name") or city,
        "users": data.get("users"),
        "average_mood": data.get("averageMood"),
        "average_who5": data.get("averageWho5"),
    }


class TeduhLoginFailed(Exception):
    """Email atau password Teduh salah."""


def teduh_login(email: str, password: str) -> str:
    """Masuk ke Teduh sekali untuk mencari Kode Teduh (id akun) pengguna.

    Password tidak disimpan dan tidak ditulis ke log. Token Teduh yang didapat langsung dibuang.
    """
    base = os.getenv("TEDUH_BASE_URL", "https://teduh.stei.site/api").rstrip("/")
    url = f"{base}/auth/login"
    start = time.monotonic()
    try:
        resp = httpx.post(url, json={"email": email, "password": password},
                          headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError as exc:
        log.warning("partner=teduh status=error ms=%d path=/auth/login error=%s",
                    (time.monotonic() - start) * 1000, type(exc).__name__)
        raise PartnerUnavailable("teduh tidak bisa dihubungi") from exc
    log.info("partner=teduh status=%d ms=%d path=/auth/login", resp.status_code, (time.monotonic() - start) * 1000)
    if resp.status_code in (400, 401):
        raise TeduhLoginFailed()
    if resp.status_code != 200:
        raise PartnerUnavailable(f"teduh membalas {resp.status_code}")
    try:
        user_id = resp.json()["user"]["id"]
    except (ValueError, KeyError, TypeError) as exc:
        raise PartnerUnavailable("jawaban login teduh tidak dikenali") from exc
    return str(user_id)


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


# ---------- TidurKu pribadi: data tidur pengguna lewat login TidurKu miliknya ----------
# Polanya sama dengan aplikasi Teduh: pengguna masuk ke akun TidurKu-nya sendiri (password atau
# akun bersama), Healthify menyimpan token login TidurKu yang berumur pendek, lalu membaca
# /sleep-sessions miliknya. Password dan token tidak pernah ditulis ke log.
class TidurkuLoginFailed(Exception):
    """Email/password TidurKu salah, atau token akun bersama ditolak."""


class TidurkuNeedsPassword(Exception):
    """TidurKu minta password akun TidurKu sekali (LINK_REQUIRES_PASSWORD)."""


class TidurkuTokenExpired(Exception):
    """Token login TidurKu sudah tidak berlaku (401)."""


def _tidurku_base() -> str:
    return os.getenv("TIDURKU_BASE_URL", "https://nomtan.stei.fun/api").rstrip("/")


def _tidurku_call(method: str, path: str, *, body: dict | None = None, token: str | None = None):
    """Panggil TidurKu tanpa API key. Hanya path (tanpa query) yang dicatat."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    log_path = path.split("?")[0]
    start = time.monotonic()
    try:
        resp = httpx.request(method, _tidurku_base() + path, json=body, headers=headers, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError as exc:
        log.warning("partner=tidurku status=error ms=%d path=%s error=%s",
                    (time.monotonic() - start) * 1000, log_path, type(exc).__name__)
        raise PartnerUnavailable("tidurku tidak bisa dihubungi") from exc
    log.info("partner=tidurku status=%d ms=%d path=%s", resp.status_code, (time.monotonic() - start) * 1000, log_path)
    return resp


def _tidurku_session(resp, fallback_email: str | None) -> dict:
    try:
        data = resp.json()
    except ValueError as exc:
        raise PartnerUnavailable("jawaban tidurku tidak terbaca") from exc
    token = data.get("accessToken") or data.get("access_token")
    if not isinstance(token, str) or not token:
        raise PartnerUnavailable("tidurku tidak memberi token")
    seconds = data.get("expiresIn") or data.get("expires_in")
    seconds = seconds if isinstance(seconds, (int, float)) and seconds > 0 else 24 * 3600
    user = data.get("user") if isinstance(data.get("user"), dict) else {}
    return {"token": token, "expires_in": float(seconds), "email": user.get("email") or fallback_email}


def tidurku_login(email: str, password: str) -> dict:
    """POST /auth/login TidurKu -> {token, expires_in, email}."""
    resp = _tidurku_call("POST", "/auth/login", body={"email": email, "password": password})
    if resp.status_code in (400, 401, 404):
        raise TidurkuLoginFailed()
    if resp.status_code != 200 and resp.status_code != 201:
        raise PartnerUnavailable(f"tidurku membalas {resp.status_code}")
    return _tidurku_session(resp, email)


def tidurku_federated(assertion: str, password: str | None = None, email: str | None = None) -> dict:
    """POST /auth/federated TidurKu dengan token jaminan Healthify -> {token, expires_in, email}."""
    body = {"token": assertion}
    if password:
        body["password"] = password
    resp = _tidurku_call("POST", "/auth/federated", body=body)
    if resp.status_code == 409 and _error_code(resp) == "LINK_REQUIRES_PASSWORD":
        raise TidurkuNeedsPassword()
    if resp.status_code in (400, 401, 403):
        raise TidurkuLoginFailed()
    if resp.status_code not in (200, 201):
        raise PartnerUnavailable(f"tidurku membalas {resp.status_code}")
    return _tidurku_session(resp, email)


def _wib_day(value: str) -> str | None:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone(timedelta(hours=7))).date().isoformat()


def tidurku_sleep(token: str, days: int = 14, today: str | None = None) -> list[dict]:
    """Catatan tidur pengguna -> [{day, minutes}] per hari bangun (WIB), urut naik."""
    end = datetime.fromisoformat(today).date() if today else datetime.now(timezone(timedelta(hours=7))).date()
    start = (end - timedelta(days=days)).isoformat()
    resp = _tidurku_call("GET", f"/sleep-sessions?from={start}&limit=100", token=token)
    if resp.status_code == 401:
        raise TidurkuTokenExpired()
    if resp.status_code != 200:
        raise PartnerUnavailable(f"tidurku membalas {resp.status_code}")
    try:
        data = resp.json()
    except ValueError as exc:
        raise PartnerUnavailable("jawaban tidurku tidak terbaca") from exc
    items = data.get("items") if isinstance(data, dict) else data
    total: dict[str, float] = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        day = _wib_day(it.get("endAt") or it.get("end_at") or "")
        minutes = it.get("durationMinutes", it.get("duration_minutes"))
        if day and isinstance(minutes, (int, float)) and minutes > 0:
            total[day] = total.get(day, 0) + minutes
    return [{"day": d, "minutes": round(m)} for d, m in sorted(total.items())]
