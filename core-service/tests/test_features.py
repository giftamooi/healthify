"""Tes fitur baru: peta 7 hari, misi & poin, apotek, kondisi (Teduh + TidurKu), docs."""
import pytest
from fastapi.testclient import TestClient

from app import partners, pharmacy, weather
from app.domain import DayCondition

TEDUH_CODE = "3f2b8c1e-4a5d-4c8e-9b1a-2d3e4f5a6b7c"
FAKE_PHARMACIES = [
    {"id": "node-1", "name": "Apotek Dago", "latitude": -6.885, "longitude": 107.613, "distance_km": 0.6,
     "address": "Jl. Ir. H. Juanda", "opening_hours": "Mo-Su 08:00-22:00", "open_24h": None},
    {"id": "way-2", "name": "Apotek Taman Sari", "latitude": -6.9, "longitude": 107.6, "distance_km": 2.2,
     "address": None, "opening_hours": "24/7", "open_24h": True},
]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    monkeypatch.setenv("API_KEYS", "kunci-uji")
    # Tidak memanggil internet saat tes
    fake = [DayCondition(f"2026-12-0{i+1}", 90.0, 15.0) for i in range(7)]
    monkeypatch.setattr(weather, "fetch_forecast", lambda lat, lon, days=7: fake)
    monkeypatch.setattr(pharmacy, "nearby", lambda lat, lon, radius_m=3000: FAKE_PHARMACIES)
    monkeypatch.setattr(partners, "teduh_summary", lambda code: {
        "average_mood_7d": 2.6, "latest_who5": 48, "updated_at": "2026-12-07T10:00:00.000Z"})
    monkeypatch.setattr(partners, "tidurku_city", lambda city: {
        "average_score": 71, "sample_size": 12, "period_days": 7})
    monkeypatch.setattr(partners, "teduh_city", lambda city, days=7: {
        "available": True, "name": "Bandung", "users": 8, "average_mood": 3.6, "average_who5": 58.2})
    from app.main import app

    with TestClient(app) as c:
        yield c


def login(client):
    creds = {"email": "a@b.co", "password": "rahasia123"}
    client.post("/api/auth/register", json=creds)
    token = client.post("/api/auth/login", json=creds).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def with_profile(client):
    h = login(client)
    client.put("/api/profile", headers=h, json={"latitude": -6.89, "longitude": 107.61, "city": "Bandung", "vulnerabilities": ["asma"]})
    return h


# ---------- docs ----------
def test_docs_page_is_themed(client):
    r = client.get("/api/docs")
    assert r.status_code == 200 and "Healthify API" in r.text and "Nunito" in r.text
    spec = client.get("/api/openapi.json").json()
    assert {t["name"] for t in spec["tags"]} >= {"apotek", "kondisi", "misi"}


# ---------- risiko ----------
def test_readiness_has_days_and_runout_date(client):
    h = with_profile(client)
    client.post("/api/medicines", headers=h, json={"name": "Salbutamol", "dose_per_intake": 1, "intakes_per_day": 2, "stock_units": 6})
    r = client.get("/api/readiness", headers=h).json()
    assert len(r["days"]) == 7 and r["days"][0] == {"date": "2026-12-01", "humid": True, "rainy": True}
    assert r["stock_runs_out_on"] == "2026-12-04"  # habis setelah 3 hari


# ---------- profil ----------
def test_profile_saves_city_and_gives_points_once(client):
    h = login(client)
    body = {"latitude": -6.89, "longitude": 107.61, "city": "Bandung", "vulnerabilities": []}
    first = client.put("/api/profile", headers=h, json=body).json()
    again = client.put("/api/profile", headers=h, json=body).json()
    assert first["city"] == "Bandung" and first["points_earned"] == 20 and again["points_earned"] == 0


# ---------- obat & misi ----------
def test_intake_reduces_stock_and_completes_quest(client):
    h = with_profile(client)
    med = client.post("/api/medicines", headers=h, json={"name": "Salbutamol", "dose_per_intake": 1, "intakes_per_day": 2, "stock_units": 6}).json()
    assert med["days_left"] == 3.0 and med["points_earned"] == 10
    r = client.post(f"/api/medicines/{med['id']}/intakes", headers=h).json()
    assert r["stock_units"] == 5 and r["points_earned"] == 10
    # catatan kedua yang terlalu dekat butuh konfirmasi
    assert client.post(f"/api/medicines/{med['id']}/intakes?confirm=true", headers=h).json()["points_earned"] == 0
    quests = client.get("/api/quests/today", headers=h).json()["quests"]
    assert next(q for q in quests if q["id"] == "intake")["done"] is True
    assert any(q["id"] == "pharmacy_check" for q in quests)  # stok < 7 hari


def test_intake_on_other_users_medicine_is_404(client):
    assert client.post("/api/medicines/999/intakes", headers=login(client)).status_code == 404


def test_progress_counts_points_level_and_streak(client):
    h = with_profile(client)  # +20
    client.post("/api/medicines", headers=h, json={"name": "Vit C", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 14})  # +10
    p = client.get("/api/progress", headers=h).json()
    assert p["points"] == 30 and p["level"] == 1 and p["streak_days"] == 1
    earned = {b["id"] for b in p["badges"] if b["earned"]}
    assert {"profile_complete", "stock_safe_7"} <= earned


# ---------- apotek ----------
def test_nearby_pharmacies_and_favorites(client):
    h = with_profile(client)
    r = client.get("/api/pharmacies/nearby", headers=h).json()
    assert r["attribution"].startswith("©") and len(r["items"]) == 2 and r["points_earned"] == 10
    fav = {k: FAKE_PHARMACIES[0][k] for k in ("id", "name", "latitude", "longitude", "address", "opening_hours")}
    assert client.post("/api/pharmacies/favorites", headers=h, json=fav).status_code == 201
    assert client.post("/api/pharmacies/favorites", headers=h, json=fav).status_code == 201  # tidak dobel
    favs = client.get("/api/pharmacies/favorites", headers=h).json()
    assert len(favs) == 1 and favs[0]["is_favorite"] and favs[0]["distance_km"] is not None
    assert client.get("/api/pharmacies/nearby", headers=h).json()["items"][0]["is_favorite"] is True
    assert client.delete("/api/pharmacies/favorites/node-1", headers=h).status_code == 204
    assert client.delete("/api/pharmacies/favorites/node-1", headers=h).status_code == 404


def test_nearby_without_location_is_400(client):
    assert client.get("/api/pharmacies/nearby", headers=login(client)).status_code == 400


def test_pharmacy_source_down_is_503(client, monkeypatch):
    h = with_profile(client)

    def boom(*a, **k):
        raise pharmacy.PharmacyUnavailable("down")

    monkeypatch.setattr(pharmacy, "nearby", boom)
    assert client.get("/api/pharmacies/nearby", headers=h).status_code == 503


def test_public_pharmacies_needs_api_key(client):
    url = "/api/public/pharmacies?lat=-6.89&lon=107.61"
    assert client.get(url).status_code == 401
    assert len(client.get(url, headers={"X-API-Key": "kunci-uji"}).json()["items"]) == 2


# ---------- kondisi ----------
def test_wellbeing_not_connected_still_shows_sleep(client):
    r = client.get("/api/wellbeing", headers=with_profile(client)).json()
    assert r["teduh"]["status"] == "not_connected"
    assert r["tidurku"] == {"status": "ok", "city": "Bandung", "average_score": 71, "sample_size": 12}


def test_link_teduh_then_wellbeing(client):
    h = with_profile(client)
    assert client.put("/api/integrations/teduh", headers=h, json={"code": "bukan-uuid"}).status_code == 400
    link = client.put("/api/integrations/teduh", headers=h, json={"code": TEDUH_CODE}).json()
    assert link == {"connected": True, "verified": True}
    r = client.get("/api/wellbeing", headers=h).json()
    assert r["teduh"]["status"] == "connected" and r["teduh"]["mood_label"] == "Biasa"
    assert r["points_earned"] == 10 and r["support_url"].startswith("https://")
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is True


def test_teduh_403_removes_code(client, monkeypatch):
    h = with_profile(client)
    client.put("/api/integrations/teduh", headers=h, json={"code": TEDUH_CODE})

    def revoked(code):
        raise partners.ConsentRevoked("teduh")

    monkeypatch.setattr(partners, "teduh_summary", revoked)
    assert client.get("/api/wellbeing", headers=h).json()["teduh"]["status"] == "consent_revoked"
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is False


def test_partners_down_do_not_break_wellbeing(client, monkeypatch):
    h = with_profile(client)
    client.put("/api/integrations/teduh", headers=h, json={"code": TEDUH_CODE})

    def down(*a, **k):
        raise partners.PartnerUnavailable("mati")

    monkeypatch.setattr(partners, "teduh_summary", down)
    monkeypatch.setattr(partners, "tidurku_city", down)
    r = client.get("/api/wellbeing", headers=h)
    assert r.status_code == 200
    assert r.json()["teduh"]["status"] == "unavailable" and r.json()["tidurku"]["status"] == "unavailable"


def test_unlink_teduh(client):
    h = with_profile(client)
    client.put("/api/integrations/teduh", headers=h, json={"code": TEDUH_CODE})
    assert client.delete("/api/integrations/teduh", headers=h).status_code == 204
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is False

def test_medicine_catalog_search_and_unit_saved(client):
    h = login(client)
    assert client.get("/api/medicine-catalog?q=salb", headers=h).json()[0] == {
        "name": "Salbutamol", "form": "Inhaler", "unit": "semprot", "category": "fisik", "effects": [], "side_effects": []}
    assert client.get("/api/medicine-catalog?q=zzz", headers=h).json() == []
    med = client.post("/api/medicines", headers=h, json={"name": "Salbutamol", "unit": "semprot", "dose_per_intake": 1, "intakes_per_day": 2, "stock_units": 6}).json()
    assert med["unit"] == "semprot"


# ---------- kategori & efek samping obat ----------
def test_catalog_has_mental_category_and_side_effects(client):
    h = login(client)
    item = client.get("/api/medicine-catalog?q=sertra", headers=h).json()[0]
    assert item["category"] == "mental" and "mood" in item["effects"] and item["side_effects"]


def test_medicine_category_from_catalog_or_manual(client):
    h = login(client)
    a = client.post("/api/medicines", headers=h, json={"name": "melatonin", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10}).json()
    assert a["category"] == "mental" and a["effects"] == ["kantuk"]
    b = client.post("/api/medicines", headers=h, json={"name": "Obat racikan", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10}).json()
    assert b["category"] == "fisik" and b["effects"] == []
    c = client.post("/api/medicines", headers=h, json={"name": "Obat racikan", "category": "mental", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10}).json()
    assert c["category"] == "mental"
    bad = client.post("/api/medicines", headers=h, json={"name": "X", "category": "lain", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 1})
    assert bad.status_code == 422


def test_wellbeing_matches_medicine_effects_with_partners(client, monkeypatch):
    h = with_profile(client)
    client.put("/api/integrations/teduh", headers=h, json={"code": TEDUH_CODE})
    monkeypatch.setattr(partners, "tidurku_city", lambda city: {"average_score": 50, "sample_size": 12, "period_days": 7})
    for name in ["Sertraline", "Pseudoefedrin", "Cetirizine", "Paracetamol"]:
        client.post("/api/medicines", headers=h, json={"name": name, "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10})
    r = client.get("/api/wellbeing", headers=h).json()
    notes = {n["medicine"]: n for n in r["medicine_notes"]}
    assert notes["Sertraline"]["related_to"] == "teduh"        # mood 2.6 < 3
    assert notes["Pseudoefedrin"]["related_to"] == "tidurku"   # skor tidur 50 < 60
    assert notes["Cetirizine"]["related_to"] is None           # info umum
    assert "Paracetamol" not in notes
    assert r["medicine_notes"][-1]["medicine"] == "Cetirizine"  # info umum di belakang
    assert "bukan saran medis" in r["medicine_disclaimer"]


# ---------- pengaman minum obat ----------
def _med(client, h, per_day):
    return client.post("/api/medicines", headers=h, json={
        "name": "Cetirizine", "dose_per_intake": 1, "intakes_per_day": per_day, "stock_units": 10}).json()


def test_intake_blocked_after_daily_limit(client):
    h = login(client)
    med = _med(client, h, 1)
    assert client.post(f"/api/medicines/{med['id']}/intakes", headers=h).status_code == 201
    r = client.post(f"/api/medicines/{med['id']}/intakes?confirm=true", headers=h)
    assert r.status_code == 409 and "1 dari 1" in r.json()["detail"]
    assert client.get("/api/medicines", headers=h).json()[0]["stock_units"] == 9


def test_intake_too_soon_needs_confirmation(client):
    h = login(client)
    med = _med(client, h, 3)
    first = client.post(f"/api/medicines/{med['id']}/intakes", headers=h).json()
    assert first["taken_today"] == 1 and first["intakes_per_day"] == 3 and first["undo_until"]
    r = client.post(f"/api/medicines/{med['id']}/intakes", headers=h)
    assert r.status_code == 428 and "Yakin" in r.json()["detail"]
    assert client.post(f"/api/medicines/{med['id']}/intakes?confirm=true", headers=h).json()["taken_today"] == 2
    assert client.get("/api/medicines", headers=h).json()[0]["taken_today"] == 2


def test_undo_last_intake_returns_stock(client):
    h = login(client)
    med = _med(client, h, 2)
    assert client.delete(f"/api/medicines/{med['id']}/intakes/last", headers=h).status_code == 404
    client.post(f"/api/medicines/{med['id']}/intakes", headers=h)
    r = client.delete(f"/api/medicines/{med['id']}/intakes/last", headers=h).json()
    assert r["stock_units"] == 10 and r["taken_today"] == 0
    # setelah dibatalkan, jatah hari ini kembali
    assert client.post(f"/api/medicines/{med['id']}/intakes", headers=h).status_code == 201


def test_undo_rejected_after_window(client):
    from app.db import _db_path
    import sqlite3
    h = login(client)
    med = _med(client, h, 2)
    client.post(f"/api/medicines/{med['id']}/intakes", headers=h)
    conn = sqlite3.connect(_db_path())
    conn.execute("UPDATE intake_logs SET taken_at = '2020-01-01T08:00:00+07:00'")
    conn.commit(); conn.close()
    assert client.delete(f"/api/medicines/{med['id']}/intakes/last", headers=h).status_code == 409


# ---------- edit obat ----------
def test_patch_medicine_updates_only_sent_fields(client):
    h = login(client)
    med = client.post("/api/medicines", headers=h, json={"name": "Cetirizine", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 2}).json()
    r = client.patch(f"/api/medicines/{med['id']}", headers=h, json={"stock_units": 20})
    assert r.status_code == 200
    body = r.json()
    assert body["stock_units"] == 20 and body["intakes_per_day"] == 1 and body["name"] == "Cetirizine"
    assert body["days_left"] == 20.0 and body["side_effects"] == ["dapat menyebabkan kantuk"]
    r = client.patch(f"/api/medicines/{med['id']}", headers=h, json={"intakes_per_day": 2, "category": "mental"}).json()
    assert r["intakes_per_day"] == 2 and r["category"] == "mental" and r["stock_units"] == 20


def test_patch_medicine_validation(client):
    h = login(client)
    med = _med(client, h, 1)
    assert client.patch(f"/api/medicines/{med['id']}", headers=h, json={}).status_code == 400
    assert client.patch(f"/api/medicines/{med['id']}", headers=h, json={"stock_units": -1}).status_code == 422
    assert client.patch(f"/api/medicines/{med['id']}", headers=h, json={"category": "lain"}).status_code == 422
    assert client.patch("/api/medicines/999", headers=h, json={"stock_units": 1}).status_code == 404
    # nama tidak ikut berubah walau dikirim
    client.patch(f"/api/medicines/{med['id']}", headers=h, json={"name": "Lain", "stock_units": 3})
    assert client.get("/api/medicines", headers=h).json()[0]["name"] == "Cetirizine"


def test_patch_keeps_history_and_unlocks_daily_limit(client):
    h = login(client)
    med = _med(client, h, 1)
    client.post(f"/api/medicines/{med['id']}/intakes", headers=h)
    r = client.post(f"/api/medicines/{med['id']}/intakes?confirm=true", headers=h)
    assert r.status_code == 409 and "Edit" in r.json()["detail"]
    assert client.patch(f"/api/medicines/{med['id']}", headers=h, json={"intakes_per_day": 2}).json()["taken_today"] == 1
    # jadwal jadi 2x: catatan kedua yang dekat minta konfirmasi, lalu boleh
    assert client.post(f"/api/medicines/{med['id']}/intakes", headers=h).status_code == 428
    assert client.post(f"/api/medicines/{med['id']}/intakes?confirm=true", headers=h).json()["taken_today"] == 2


def test_other_user_cannot_patch(client):
    h = login(client)
    med = _med(client, h, 1)
    creds = {"email": "lain@b.co", "password": "rahasia123"}
    client.post("/api/auth/register", json=creds)
    h2 = {"Authorization": "Bearer " + client.post("/api/auth/login", json=creds).json()["access_token"]}
    assert client.patch(f"/api/medicines/{med['id']}", headers=h2, json={"stock_units": 99}).status_code == 404


# ---------- TidurKu pribadi (akun TidurKu pengguna) ----------
def _tidurku_fakes(monkeypatch, calls):
    from app import domain, main

    def login(email, password):
        calls.append(("login", email))
        if password != "benar":
            raise partners.TidurkuLoginFailed()
        return {"token": "tok-1", "expires_in": 3600, "email": email}

    def sleep(token, days=14, today=None):
        calls.append(("sleep", token))
        if token == "kedaluwarsa":
            raise partners.TidurkuTokenExpired()
        return [{"day": today, "minutes": 450}, {"day": "2000-01-01", "minutes": 300}]

    monkeypatch.setattr(partners, "tidurku_login", login)
    monkeypatch.setattr(partners, "tidurku_sleep", sleep)
    return main


def test_tidurku_personal_login_and_wellbeing(client, monkeypatch):
    calls = []
    _tidurku_fakes(monkeypatch, calls)
    h = with_profile(client)
    assert client.get("/api/wellbeing", headers=h).json()["tidurku_personal"]["status"] == "not_connected"
    bad = client.post("/api/integrations/tidurku/login", headers=h, json={"email": "a@b.c", "password": "salah"})
    assert bad.status_code == 400
    ok = client.post("/api/integrations/tidurku/login", headers=h, json={"email": " A@B.c ", "password": "benar"})
    assert ok.status_code == 200 and ok.json() == {"connected": True, "email": "a@b.c", "via": "password"}
    st = client.get("/api/integrations", headers=h).json()
    assert st["tidurku_connected"] is True and st["tidurku_via"] == "password"
    p = client.get("/api/wellbeing", headers=h).json()["tidurku_personal"]
    assert p["status"] == "connected" and p["nights_7d"] == 1 and p["average_minutes_7d"] == 450
    assert p["enough_nights_7d"] == 1 and p["last_night_minutes"] == 450
    client.get("/api/wellbeing", headers=h)  # dalam 5 menit: pakai data tersimpan
    assert [c for c in calls if c[0] == "sleep"] == [("sleep", "tok-1")]
    assert client.delete("/api/integrations/tidurku", headers=h).status_code == 204
    assert client.get("/api/wellbeing", headers=h).json()["tidurku_personal"]["status"] == "not_connected"


def test_tidurku_personal_expired_and_down(client, monkeypatch):
    import os
    import sqlite3

    calls = []
    _tidurku_fakes(monkeypatch, calls)
    h = with_profile(client)
    client.post("/api/integrations/tidurku/login", headers=h, json={"email": "a@b.c", "password": "benar"})
    db = sqlite3.connect(os.environ["DB_PATH"])
    db.execute("UPDATE tidurku_links SET access_token = 'kedaluwarsa'")
    db.commit()
    assert client.get("/api/wellbeing", headers=h).json()["tidurku_personal"]["status"] == "expired"

    def down(*a, **k):
        raise partners.PartnerUnavailable("mati")

    monkeypatch.setattr(partners, "tidurku_sleep", down)
    db.execute("UPDATE tidurku_links SET access_token = 'tok-2', expires_at = 9e12")
    db.commit()
    db.close()
    r = client.get("/api/wellbeing", headers=h)
    assert r.status_code == 200 and r.json()["tidurku_personal"]["status"] == "unavailable"


def test_tidurku_personal_shared_account(client, monkeypatch):
    import os
    import sqlite3

    from app import federation

    calls = []
    _tidurku_fakes(monkeypatch, calls)
    monkeypatch.setattr(federation, "issue_token", lambda uid, email, verified, aud: f"jaminan-{aud}")

    def federated(assertion, password=None, email=None):
        calls.append(("federated", assertion, password))
        if password is None and not any(c[0] == "federated" and c[2] for c in calls):
            raise partners.TidurkuNeedsPassword()
        return {"token": "tok-fed", "expires_in": 3600, "email": email}

    monkeypatch.setattr(partners, "tidurku_federated", federated)
    h = with_profile(client)
    r = client.post("/api/integrations/tidurku/akun-bersama", headers=h)
    assert r.status_code == 409
    r = client.post("/api/integrations/tidurku/akun-bersama", headers=h, json={"password": "pw-tidurku"})
    assert r.status_code == 200 and r.json()["via"] == "akun_bersama"
    assert calls[-1] == ("federated", "jaminan-tidurku", "pw-tidurku")
    db = sqlite3.connect(os.environ["DB_PATH"])
    assert db.execute("SELECT COUNT(*) FROM federation_consents WHERE audience = 'tidurku'").fetchone()[0] == 1
    # token habis: Healthify masuk ulang sendiri lewat akun bersama
    db.execute("UPDATE tidurku_links SET expires_at = 0")
    db.commit()
    db.close()
    p = client.get("/api/wellbeing", headers=h).json()["tidurku_personal"]
    assert p["status"] == "connected" and calls[-1] == ("sleep", "tok-fed")


def test_tidurku_sleep_client_groups_by_wib_day(monkeypatch, caplog):
    import httpx

    class Resp:
        status_code = 200

        def json(self):
            return {"items": [
                {"endAt": "2026-12-09T23:30:00Z", "durationMinutes": 400},  # 06.30 WIB tanggal 10
                {"endAt": "2026-12-10T08:00:00+07:00", "durationMinutes": 30},
                {"endAt": "2026-12-08T22:00:00Z", "durationMinutes": 420},
                {"endAt": "rusak", "durationMinutes": 100},
            ]}

    sent = {}

    def fake_request(method, url, json=None, headers=None, timeout=None):
        sent.update(method=method, url=url, auth=headers.get("Authorization"))
        return Resp()

    monkeypatch.setattr(httpx, "request", fake_request)
    with caplog.at_level("INFO"):
        nights = partners.tidurku_sleep("token-rahasia", today="2026-12-10")
    assert nights == [{"day": "2026-12-09", "minutes": 420}, {"day": "2026-12-10", "minutes": 430}]
    assert sent["url"].endswith("/sleep-sessions?from=2026-11-26&limit=100") and sent["auth"] == "Bearer token-rahasia"
    assert "token-rahasia" not in caplog.text and "partner=tidurku status=200" in caplog.text


# ---------- hubungkan Teduh tanpa kode ----------
def test_link_teduh_with_teduh_login(client, monkeypatch):
    h = with_profile(client)
    seen = {}

    def fake_login(email, password):
        seen["email"] = email
        return TEDUH_CODE

    monkeypatch.setattr(partners, "teduh_login", fake_login)
    r = client.post("/api/integrations/teduh/login", headers=h, json={"email": " Kamu@Contoh.com ", "password": "rahasia"})
    assert r.status_code == 200 and r.json() == {"connected": True, "verified": True}
    assert seen["email"] == "Kamu@Contoh.com"
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is True


def test_link_teduh_login_wrong_password_and_no_consent(client, monkeypatch):
    h = with_profile(client)

    def wrong(email, password):
        raise partners.TeduhLoginFailed()

    monkeypatch.setattr(partners, "teduh_login", wrong)
    r = client.post("/api/integrations/teduh/login", headers=h, json={"email": "a@b.c", "password": "x"})
    assert r.status_code == 400 and "salah" in r.json()["detail"]

    def no_consent(code):
        raise partners.ConsentRevoked("teduh")

    monkeypatch.setattr(partners, "teduh_login", lambda e, p: TEDUH_CODE)
    monkeypatch.setattr(partners, "teduh_summary", no_consent)
    r = client.post("/api/integrations/teduh/login", headers=h, json={"email": "a@b.c", "password": "x"})
    assert r.status_code == 400 and "izin" in r.json()["detail"]
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is False


def test_link_teduh_from_shared_account(client):
    import os
    import sqlite3

    h = with_profile(client)
    assert client.get("/api/integrations", headers=h).json()["teduh_account_linked"] is False
    assert client.post("/api/integrations/teduh/akun-bersama", headers=h).status_code == 400
    db = sqlite3.connect(os.environ["DB_PATH"])
    uid = db.execute("SELECT id FROM users").fetchone()[0]
    db.execute("INSERT INTO identity_links (iss, sub, user_id, linked_at) VALUES ('teduh', ?, ?, '2026-12-10')", (TEDUH_CODE, uid))
    db.commit()
    db.close()
    assert client.get("/api/integrations", headers=h).json()["teduh_account_linked"] is True
    r = client.post("/api/integrations/teduh/akun-bersama", headers=h)
    assert r.status_code == 200 and r.json()["connected"] is True
    assert client.get("/api/integrations", headers=h).json()["teduh_connected"] is True


def test_teduh_login_never_logs_password(monkeypatch, caplog):
    import httpx

    class Resp:
        status_code = 200

        def json(self):
            return {"token": "jwt-teduh", "user": {"id": TEDUH_CODE}}

    sent = {}

    def fake_post(url, json, headers, timeout):
        sent.update(url=url, body=json)
        return Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    with caplog.at_level("INFO"):
        assert partners.teduh_login("a@b.c", "rahasia-banget") == TEDUH_CODE
    assert sent["url"].endswith("/auth/login") and sent["body"]["password"] == "rahasia-banget"
    assert "rahasia-banget" not in caplog.text and "jwt-teduh" not in caplog.text and "a@b.c" not in caplog.text


# ---------- mood per kota dari Teduh ----------
def test_wellbeing_has_teduh_city_mood_without_account(client):
    h = with_profile(client)
    r = client.get("/api/wellbeing", headers=h).json()
    assert r["teduh"]["status"] == "not_connected"
    assert r["teduh_city"] == {"status": "ok", "city": "Bandung", "average_mood": 3.6, "mood_label": "Baik",
                               "average_who5": 58.2, "users": 8}


def test_teduh_city_states(client, monkeypatch):
    h = with_profile(client)
    monkeypatch.setattr(partners, "teduh_city", lambda city, days=7: {
        "available": False, "name": "Bandung", "users": None, "average_mood": None, "average_who5": None})
    assert client.get("/api/wellbeing", headers=h).json()["teduh_city"]["status"] == "not_enough_data"

    def unsupported(city, days=7):
        raise partners.CityNotSupported(city)

    monkeypatch.setattr(partners, "teduh_city", unsupported)
    assert client.get("/api/wellbeing", headers=h).json()["teduh_city"]["status"] == "unsupported_city"

    def down(city, days=7):
        raise partners.PartnerUnavailable("mati")

    monkeypatch.setattr(partners, "teduh_city", down)
    r = client.get("/api/wellbeing", headers=h)
    assert r.status_code == 200 and r.json()["teduh_city"]["status"] == "unavailable"


def test_teduh_city_id_and_request(monkeypatch):
    assert partners.teduh_city_id(" Kota Bandung ") == "bandung"
    assert partners.teduh_city_id("Jatinangor") == "jatinangor"
    monkeypatch.setenv("TEDUH_API_KEY", "kunci")
    seen = {}

    def fake_get(service, url, key):
        seen.update(service=service, url=url, key=key)
        return {"city": "bandung", "name": "Bandung", "periodDays": 7, "available": True,
                "users": 8, "averageMood": 3.6, "averageWho5": 58.2}

    monkeypatch.setattr(partners, "_get", fake_get)
    assert partners.teduh_city("Bandung")["average_mood"] == 3.6
    assert seen["url"].endswith("/partner/wellbeing-index?city=bandung&days=7") and seen["key"] == "kunci"
    with pytest.raises(partners.CityNotSupported):
        partners.teduh_city("Kecamatan Coblong")


def test_medicine_notes_use_personal_sleep_when_linked(client, monkeypatch):
    h = with_profile(client)
    monkeypatch.setattr(partners, "tidurku_city", lambda city: {"average_score": 77, "sample_size": 12, "period_days": 7})
    client.post("/api/medicines", headers=h, json={"name": "Montelukast", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10})
    # tanpa akun TidurKu: skor kota 77 bagus, jadi catatan umum saja
    r = client.get("/api/wellbeing", headers=h).json()
    assert r["medicine_notes"][0]["related_to"] is None
    # akun TidurKu tersambung, rata-rata 4 j 13 m: catatan ditautkan ke TidurKu walau skor kota bagus
    monkeypatch.setattr(partners, "tidurku_login", lambda e, p: {"token": "t", "expires_in": 3600, "email": e})
    monkeypatch.setattr(partners, "tidurku_sleep", lambda token, days=14, today=None: [{"day": today, "minutes": 253}])
    client.post("/api/integrations/tidurku/login", headers=h, json={"email": "a@b.c", "password": "x"})
    note = client.get("/api/wellbeing", headers=h).json()["medicine_notes"][0]
    assert note["related_to"] == "tidurku" and note["text"].startswith("Tidurmu 7 hari terakhir rata-rata 4 j 13 m, dan Montelukast")


def test_medicine_notes_personal_sleep_enough_overrides_bad_city(client, monkeypatch):
    h = with_profile(client)
    monkeypatch.setattr(partners, "tidurku_city", lambda city: {"average_score": 40, "sample_size": 12, "period_days": 7})
    monkeypatch.setattr(partners, "tidurku_login", lambda e, p: {"token": "t", "expires_in": 3600, "email": e})
    monkeypatch.setattr(partners, "tidurku_sleep", lambda token, days=14, today=None: [{"day": today, "minutes": 450}])
    client.post("/api/medicines", headers=h, json={"name": "Montelukast", "dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 10})
    client.post("/api/integrations/tidurku/login", headers=h, json={"email": "a@b.c", "password": "x"})
    assert client.get("/api/wellbeing", headers=h).json()["medicine_notes"][0]["related_to"] is None
