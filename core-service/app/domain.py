"""Logika inti Healthify (subdomain core): skor risiko musiman + kesiapan stok.

Sengaja berupa fungsi murni (tanpa database/HTTP) supaya mudah diuji dan
menjadi tempat aturan bisnis dari makalah DDD.
"""
from dataclasses import dataclass

HUMID_DAY_THRESHOLD = 80      # % kelembaban rata-rata -> "hari lembab"
RAINY_DAY_THRESHOLD_MM = 10   # mm curah hujan -> "hari hujan lebat"
VULNERABILITY_BOOST = 1.2     # pengguna rentan -> skor x1.2 (maks 100)


@dataclass(frozen=True)
class DayCondition:
    """Istilah domain kita sendiri (hasil terjemahan dari data Open-Meteo)."""
    date: str
    humidity_mean: float
    rain_mm: float

    @property
    def is_humid(self) -> bool:
        return self.humidity_mean >= HUMID_DAY_THRESHOLD

    @property
    def is_rainy(self) -> bool:
        return self.rain_mm >= RAINY_DAY_THRESHOLD_MM


def risk_score(days: list[DayCondition], vulnerabilities: list[str]) -> int:
    """Skor 0-100. Makin banyak hari lembab/hujan, makin tinggi."""
    if not days:
        return 0
    humid_ratio = sum(d.is_humid for d in days) / len(days)
    rainy_ratio = sum(d.is_rainy for d in days) / len(days)
    score = 100 * (0.6 * humid_ratio + 0.4 * rainy_ratio)
    if vulnerabilities:
        score *= VULNERABILITY_BOOST
    return min(100, round(score))


def risk_level(score: int) -> str:
    if score >= 67:
        return "tinggi"
    if score >= 34:
        return "sedang"
    return "rendah"


def stock_days_left(medicines: list[dict]) -> float | None:
    """Sisa hari stok untuk obat yang paling cepat habis. None bila tak ada obat."""
    left = []
    for m in medicines:
        daily_use = m["dose_per_intake"] * m["intakes_per_day"]
        if daily_use > 0:
            left.append(m["stock_units"] / daily_use)
    return min(left) if left else None


def readiness_advice(level: str, days_left: float | None, horizon_days: int) -> str:
    if days_left is None:
        return "Belum ada obat rutin yang dicatat."
    if level != "rendah" and days_left < horizon_days:
        return (
            f"Risiko {level} diperkirakan dalam {horizon_days} hari ke depan, "
            f"sedangkan stok obat hanya cukup sekitar {days_left:.0f} hari. "
            "Pertimbangkan menambah stok sebelum periode rawan."
        )
    return "Stok obat cukup untuk periode ini."


# ---------- peta 7 hari ----------
def day_summary(days: list[DayCondition]) -> list[dict]:
    """Kondisi per hari untuk 'Peta 7 hari' di aplikasi."""
    return [{"date": d.date, "humid": d.is_humid, "rainy": d.is_rainy} for d in days]


def stock_runout_date(days: list[DayCondition], days_left: float | None) -> str | None:
    """Tanggal (dari prakiraan) saat stok diperkirakan habis; None bila cukup/tidak ada obat."""
    if days_left is None or not days or days_left >= len(days):
        return None
    return days[int(days_left)].date


# ---------- misi, poin, level (gamifikasi) ----------
# Poin hanya dari aksi sehat; tiap jenis aksi dihitung sekali per hari. Tidak ada pengurangan poin.
POINTS = {
    "intake": 10,            # mencatat minum obat
    "medicine_added": 10,    # menambah obat ke lemari
    "pharmacy_check": 10,    # mengecek apotek terdekat
    "wellbeing_check": 10,   # mengecek kondisi (Teduh + TidurKu)
    "profile_complete": 20,  # mengisi lokasi profil
}
POINTS_PER_LEVEL = 50
LEVEL_TITLES = ["Pemula", "Mulai Rutin", "Penjaga Rajin", "Siaga Musim", "Sahabat Kapsi"]
LOW_STOCK_DAYS = 7


def level_info(points: int) -> dict:
    level = points // POINTS_PER_LEVEL + 1
    return {
        "level": level,
        "title": LEVEL_TITLES[min(level, len(LEVEL_TITLES)) - 1],
        "points": points,
        "level_start": (level - 1) * POINTS_PER_LEVEL,
        "next_level_at": level * POINTS_PER_LEVEL,
    }


def streak_days(active_days: set[str], today: str) -> int:
    """Hari beruntun sampai hari ini (atau kemarin, kalau hari ini belum ada aksi)."""
    from datetime import date, timedelta

    d = date.fromisoformat(today)
    if today not in active_days:
        d -= timedelta(days=1)
    n = 0
    while d.isoformat() in active_days:
        n += 1
        d -= timedelta(days=1)
    return n


def longest_streak(active_days: set[str]) -> int:
    from datetime import date, timedelta

    best = 0
    for s in active_days:
        d = date.fromisoformat(s)
        if (d - timedelta(days=1)).isoformat() in active_days:
            continue  # bukan awal rangkaian
        n = 0
        while (d + timedelta(days=n)).isoformat() in active_days:
            n += 1
        best = max(best, n)
    return best


def badges(*, longest: int, has_location: bool, stock_left: float | None, teduh_linked: bool) -> list[dict]:
    return [
        {"id": "streak_5", "name": "5 hari beruntun", "earned": longest >= 5},
        {"id": "profile_complete", "name": "Profil lengkap", "earned": has_location},
        {"id": "stock_safe_7", "name": "Stok aman 7 hari", "earned": stock_left is not None and stock_left >= LOW_STOCK_DAYS},
        {"id": "teduh_linked", "name": "Teduh terhubung", "earned": teduh_linked},
    ]


def daily_quests(*, done_today: set[str], has_location: bool, has_medicines: bool, stock_left: float | None) -> list[dict]:
    """Misi hari ini, disusun dari kondisi pengguna. Paling banyak 3."""
    quests = []
    if not has_location:
        quests.append(("profile_complete", "Lengkapi profil", "Lokasi dan kerentanan"))
    if has_medicines:
        quests.append(("intake", "Catat minum obat", "Tandai obat yang sudah diminum"))
    else:
        quests.append(("medicine_added", "Catat obat rutinmu", "Tambah obat ke lemari"))
    if stock_left is not None and stock_left < LOW_STOCK_DAYS:
        quests.append(("pharmacy_check", "Cek apotek terdekat", "Stok obat menipis, cari apotek di sekitarmu"))
    quests.append(("wellbeing_check", "Cek kondisimu", "Mood & tidur"))
    return [
        {"id": k, "title": t, "subtitle": s, "points": POINTS[k], "done": k in done_today}
        for k, t, s in quests[:3]
    ]


# ---------- kondisi (Teduh + TidurKu) ----------
MOOD_LABELS = ["Berat", "Sedih", "Biasa", "Baik", "Senang"]


def mood_label(avg: float | None) -> str | None:
    if avg is None:
        return None
    return MOOD_LABELS[max(1, min(5, round(avg))) - 1]


def needs_support(avg_mood: float | None, who5: float | None) -> bool:
    """Tampilkan ajakan ke layanan bantuan. Bukan diagnosis, hanya ambang sederhana."""
    return (avg_mood is not None and avg_mood <= 2.0) or (who5 is not None and who5 < 28)


def wellbeing_message(avg_mood: float | None, sleep_score: float | None) -> str:
    low_mood = avg_mood is not None and avg_mood < 3
    low_sleep = sleep_score is not None and sleep_score < 60
    if low_mood and low_sleep:
        return "Mood dan tidur di sekitarmu sedang kurang baik. Istirahat cukup dan jaga stok obatmu."
    if low_mood:
        return "Mood-mu sedang turun. Istirahat dulu, Kapsi jaga stok obatmu."
    if low_sleep:
        return "Skor tidur di kotamu sedang rendah. Usahakan tidur 7–9 jam."
    if avg_mood is None and sleep_score is None:
        return "Hubungkan Teduh untuk melihat kondisimu di sini."
    return "Kondisimu minggu ini cukup baik. Pertahankan, ya!"


# ---------- efek samping obat x data partner ----------
LOW_MOOD = 3          # rata-rata mood Teduh 1-5, di bawah ini dianggap turun
LOW_SLEEP_SCORE = 60  # skor tidur TidurKu 0-100, di bawah ini dianggap rendah
MEDICINE_DISCLAIMER = (
    "Info efek samping umum dari label obat, bukan saran medis. "
    "Jangan mengubah dosis atau menghentikan obat tanpa bertanya ke dokter atau apoteker."
)


LOW_PERSONAL_SLEEP_MINUTES = 6 * 60  # rata-rata tidur pribadi 7 hari di bawah ini dianggap kurang


def _hm(minutes: float) -> str:
    m = round(minutes)
    return f"{m // 60} j {m % 60:02d} m"


def medicine_notes(meds: list[dict], avg_mood: float | None, sleep_score: float | None,
                   personal_sleep_minutes: float | None = None) -> list[dict]:
    """Cocokkan efek obat pengguna dengan data Teduh (mood) dan TidurKu (tidur).

    `meds` berisi dict dengan kunci name, effects (list), dan side_effects (list teks).
    Setiap obat yang punya efek tetap muncul (related_to = null). Bila data partner
    menunjukkan tidur rendah atau mood turun, catatannya ditautkan ke partner itu.
    """
    # tidur pribadi dari akun TidurKu pengguna lebih tepat daripada skor kota, jadi dipakai bila ada
    if personal_sleep_minutes is not None:
        low_sleep = personal_sleep_minutes < LOW_PERSONAL_SLEEP_MINUTES
        sleep_intro = f"Tidurmu 7 hari terakhir rata-rata {_hm(personal_sleep_minutes)}"
    else:
        low_sleep = sleep_score is not None and sleep_score < LOW_SLEEP_SCORE
        sleep_intro = "Skor tidur di kotamu sedang rendah"
    low_mood = avg_mood is not None and avg_mood < LOW_MOOD
    notes = []
    for m in meds:
        effects = set(m.get("effects") or [])
        if not effects:
            continue
        name, effect_text = m["name"], ", ".join(m["side_effects"])
        if low_mood and "mood" in effects:
            text = (f"Mood-mu minggu ini sedang turun, dan {name} {effect_text}. "
                    "Ceritakan ke doktermu, jangan menghentikan obat sendiri.")
            related = "teduh"
        elif low_sleep and effects & {"susah_tidur", "pola_tidur"}:
            text = (f"{sleep_intro}, dan {name} {effect_text}. "
                    "Bila tidurmu terganggu, tanyakan ke apoteker atau dokter.")
            related = "tidurku"
        else:
            text = f"{name} {effect_text}."
            related = None
        notes.append({"medicine": name, "category": m.get("category"), "effects": sorted(effects),
                      "text": text, "related_to": related})
    # yang terkait data partner tampil lebih dulu
    return sorted(notes, key=lambda n: n["related_to"] is None)


# ---------- pengaman catat minum obat ----------
UNDO_WINDOW_MINUTES = 10


def min_gap_hours(intakes_per_day: int) -> float:
    """Jarak minimal sebelum muncul peringatan: setengah dari jarak ideal antar minum.

    1x sehari -> 12 jam, 2x -> 6 jam, 3x -> 4 jam, 4x -> 3 jam.
    """
    return 24 / intakes_per_day / 2


def intake_check(*, taken_today: int, intakes_per_day: int, hours_since_last: float | None) -> str:
    """Kembalikan 'ok', 'limit' (jatah hari ini habis), atau 'too_soon' (perlu konfirmasi).

    Batasnya adalah jadwal yang diisi pengguna dari resep/label, bukan dosis maksimal medis.
    """
    if taken_today >= intakes_per_day:
        return "limit"
    if hours_since_last is not None and hours_since_last < min_gap_hours(intakes_per_day):
        return "too_soon"
    return "ok"


# ---------- tidur pribadi dari TidurKu ----------
ENOUGH_SLEEP_MINUTES = 7 * 60  # batas bawah tidur cukup untuk orang dewasa


def sleep_summary(nights: list[dict], today: str) -> dict:
    """Ringkasan 7 hari terakhir (sampai hari ini) dari [{day, minutes}]. Pengamatan, bukan diagnosis."""
    from datetime import date, timedelta

    end = date.fromisoformat(today)
    start = (end - timedelta(days=6)).isoformat()
    week = [n for n in nights if start <= n["day"] <= today]
    if not week:
        return {"nights_7d": 0, "average_minutes_7d": None, "enough_nights_7d": 0,
                "last_night_minutes": None, "last_night_day": None}
    last = max(week, key=lambda n: n["day"])
    return {
        "nights_7d": len(week),
        "average_minutes_7d": round(sum(n["minutes"] for n in week) / len(week)),
        "enough_nights_7d": sum(n["minutes"] >= ENOUGH_SLEEP_MINUTES for n in week),
        "last_night_minutes": last["minutes"],
        "last_night_day": last["day"],
    }
