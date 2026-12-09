import logging

import httpx

from app import partners


def test_partner_call_is_logged_without_key_or_user_code(monkeypatch, caplog):
    partners._cache.clear()
    req = httpx.Request("GET", "https://teduh.example/api/partner/users/kode-rahasia/wellbeing-summary")
    monkeypatch.setattr(partners.httpx, "get",
                        lambda url, headers, timeout: httpx.Response(200, json={"ok": True}, request=req))
    with caplog.at_level(logging.INFO, logger="healthify.partner"):
        partners._get("teduh", str(req.url), "kunci-rahasia")
        partners._get("teduh", str(req.url), "kunci-rahasia")
    assert "partner=teduh status=200" in caplog.text
    assert "partner=teduh cache=hit" in caplog.text
    assert "kode-rahasia" not in caplog.text and "kunci-rahasia" not in caplog.text
    partners._cache.clear()


def test_not_enough_data_is_its_own_error(monkeypatch):
    partners._cache.clear()
    req = httpx.Request("GET", "https://tidurku.example/api/public/aggregate/score?city=Bandung")
    body = {"code": "NOT_ENOUGH_DATA", "detail": "Data agregat belum mencukupi."}
    monkeypatch.setattr(partners.httpx, "get", lambda url, headers, timeout: httpx.Response(404, json=body, request=req))
    try:
        partners._get("tidurku", str(req.url), "k")
    except partners.PartnerNoData:
        pass
    else:
        raise AssertionError("harus PartnerNoData")
