"""Anti-corruption layer untuk data apotek dari OpenStreetMap (Overpass API).

Hanya file ini yang tahu format Overpass. Server utama sering sibuk (502),
jadi kita coba beberapa server berurutan dan menyimpan hasil 1 jam.
"""
import math
import time

import httpx

# Urutan awal. Server yang terakhir berhasil dipindah ke depan (lihat nearby()).
# overpass-api.de di belakang: jaringan hotspot STB sempat diblokir di sana.
MIRRORS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
MIRROR_TIMEOUT_SECONDS = 15
FALLBACK_RADIUS_M = 10000  # bila radius awal kosong, cari yang terdekat sampai 10 km
USER_AGENT = "TugasBesar-TST/1.0 (kelompok-healthify)"
CACHE_TTL_SECONDS = 3600
EMPTY_TTL_SECONDS = 300
MAX_RESULTS = 20
ATTRIBUTION = "© kontributor OpenStreetMap"
_cache: dict[tuple, tuple[float, list[dict]]] = {}


class PharmacyUnavailable(Exception):
    """Semua server Overpass gagal / respons tidak sesuai."""


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _address(tags: dict) -> str | None:
    street = tags.get("addr:street")
    if not street:
        return tags.get("addr:full")
    number = tags.get("addr:housenumber")
    return f"{street} No. {number}" if number else street


def parse_elements(elements: list[dict], lat: float, lon: float) -> list[dict]:
    """Ubah elemen Overpass menjadi apotek versi Healthify, urut dari yang terdekat."""
    out = []
    for el in elements:
        if el.get("type") == "node":
            plat, plon = el.get("lat"), el.get("lon")
        else:  # way / relation memakai titik tengah
            center = el.get("center") or {}
            plat, plon = center.get("lat"), center.get("lon")
        if plat is None or plon is None:
            continue
        tags = el.get("tags") or {}
        hours = tags.get("opening_hours")
        out.append({
            "id": f"{el['type']}-{el['id']}",
            "name": tags.get("name") or "Apotek (tanpa nama)",
            "latitude": plat,
            "longitude": plon,
            "distance_km": round(distance_km(lat, lon, plat, plon), 2),
            "address": _address(tags),
            "opening_hours": hours,
            "open_24h": True if hours == "24/7" else None,
        })
    out.sort(key=lambda p: p["distance_km"])
    return out[:MAX_RESULTS]


def nearby(lat: float, lon: float, radius_m: int = 3000) -> list[dict]:
    key = (round(lat, 3), round(lon, 3), radius_m)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
        return hit[1]

    query = (
        f"[out:json][timeout:20];"
        f"(node[amenity=pharmacy](around:{radius_m},{lat},{lon});"
        f"way[amenity=pharmacy](around:{radius_m},{lat},{lon}););"
        f"out center 60;"
    )
    last_error = "tidak ada server"
    for url in list(MIRRORS):
        try:
            resp = httpx.post(url, data={"data": query}, headers={"User-Agent": USER_AGENT},
                              timeout=MIRROR_TIMEOUT_SECONDS)
            resp.raise_for_status()
            data = resp.json()
            # Overpass yang sibuk tetap membalas 200, tetapi dengan "remark" (misalnya query timed out)
            # dan daftar kosong. Itu bukan "tidak ada apotek", jadi coba server berikutnya.
            if data.get("remark") or data.get("error"):
                raise ValueError(data.get("remark") or data.get("error"))
            result = parse_elements(data["elements"], lat, lon)
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            last_error = f"{url}: {exc}"
            continue
        # server yang berhasil dicoba paling dulu untuk permintaan berikutnya
        MIRRORS.remove(url)
        MIRRORS.insert(0, url)
        # Hasil kosong hanya disimpan sebentar, supaya cepat dicoba lagi
        _cache[key] = (time.time() if result else time.time() - CACHE_TTL_SECONDS + EMPTY_TTL_SECONDS, result)
        return result
    raise PharmacyUnavailable(last_error)


def nearest(lat: float, lon: float, radius_m: int = 3000) -> tuple[list[dict], int]:
    """Apotek dalam radius. Bila kosong, perluas sampai 10 km supaya tetap ada yang terdekat.
    Mengembalikan (daftar apotek, radius yang akhirnya dipakai)."""
    items = nearby(lat, lon, radius_m)
    if items or radius_m >= FALLBACK_RADIUS_M:
        return items, radius_m
    return nearby(lat, lon, FALLBACK_RADIUS_M), FALLBACK_RADIUS_M
