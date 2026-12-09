from app.domain import (
    DayCondition,
    readiness_advice,
    risk_level,
    risk_score,
    stock_days_left,
)


def days(humidity, rain, n=7):
    return [DayCondition(f"2026-12-0{i+1}", humidity, rain) for i in range(n)]


def test_dry_week_is_low_risk():
    assert risk_level(risk_score(days(60, 0), [])) == "rendah"


def test_wet_humid_week_is_high_risk():
    assert risk_score(days(90, 20), []) == 100
    assert risk_level(100) == "tinggi"


def test_vulnerability_raises_score():
    base = risk_score(days(85, 0), [])          # 60
    boosted = risk_score(days(85, 0), ["asma"])  # 72
    assert boosted > base


def test_stock_days_left_uses_fastest_running_out():
    meds = [
        {"dose_per_intake": 1, "intakes_per_day": 2, "stock_units": 20},  # 10 hari
        {"dose_per_intake": 1, "intakes_per_day": 1, "stock_units": 3},   # 3 hari
    ]
    assert stock_days_left(meds) == 3


def test_advice_warns_when_stock_short_and_risk_high():
    assert "menambah stok" in readiness_advice("tinggi", 3, 7)
    assert "cukup" in readiness_advice("rendah", 3, 7)


# ---------- fitur baru ----------
from app.domain import (  # noqa: E402
    daily_quests,
    level_info,
    longest_streak,
    mood_label,
    needs_support,
    stock_runout_date,
    streak_days,
)


def test_runout_date_inside_forecast():
    d = days(90, 15)
    assert stock_runout_date(d, 2.7) == "2026-12-03"
    assert stock_runout_date(d, 10) is None
    assert stock_runout_date(d, None) is None


def test_level_and_title():
    assert level_info(120) == {"level": 3, "title": "Penjaga Rajin", "points": 120, "level_start": 100, "next_level_at": 150}
    assert level_info(0)["level"] == 1


def test_streak_counts_back_from_today_or_yesterday():
    active = {"2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07"}
    assert streak_days(active, "2026-12-08") == 4  # hari ini belum ada aksi
    assert streak_days(active | {"2026-12-08"}, "2026-12-08") == 5
    assert streak_days({"2026-12-01"}, "2026-12-08") == 0
    assert longest_streak(active | {"2026-12-01"}) == 4


def test_quests_follow_user_state():
    q = daily_quests(done_today={"intake"}, has_location=True, has_medicines=True, stock_left=2.7)
    assert [x["id"] for x in q] == ["intake", "pharmacy_check", "wellbeing_check"] and q[0]["done"]
    q = daily_quests(done_today=set(), has_location=False, has_medicines=False, stock_left=None)
    assert [x["id"] for x in q] == ["profile_complete", "medicine_added", "wellbeing_check"]


def test_mood_label_and_support():
    assert mood_label(2.6) == "Biasa" and mood_label(None) is None
    assert needs_support(1.8, None) and needs_support(None, 20) and not needs_support(3.4, 56)


def test_intake_check_rules():
    from app.domain import intake_check, min_gap_hours
    assert min_gap_hours(1) == 12 and min_gap_hours(3) == 4
    assert intake_check(taken_today=0, intakes_per_day=1, hours_since_last=None) == "ok"
    assert intake_check(taken_today=1, intakes_per_day=1, hours_since_last=20) == "limit"
    assert intake_check(taken_today=1, intakes_per_day=3, hours_since_last=1) == "too_soon"
    assert intake_check(taken_today=1, intakes_per_day=3, hours_since_last=5) == "ok"
