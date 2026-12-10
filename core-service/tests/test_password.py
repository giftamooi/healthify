import logging
import re

import pytest
from fastapi.testclient import TestClient

from app import federation


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    federation._rate.clear()
    from app.main import app

    with TestClient(app) as c:
        yield c


def register(client, email="budi@contoh.com", pw="passwordlama1"):
    assert client.post("/api/auth/register", json={"email": email, "password": pw}).status_code == 201


def login(client, email="budi@contoh.com", pw="passwordlama1"):
    return client.post("/api/auth/login", json={"email": email, "password": pw})


def ask_code(client, caplog, email="budi@contoh.com"):
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        r = client.post("/api/auth/password/forgot", json={"email": email})
    assert r.status_code == 202
    m = re.search(r"jenis=lupa-password ke=\S+ kode=(\d{6})", caplog.text)
    return m.group(1) if m else None


def test_forgot_and_reset_password(client, caplog):
    register(client)
    code = ask_code(client, caplog)
    assert code
    bad = client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": "000000" if code != "000000" else "111111", "new_password": "passwordbaru1"})
    assert bad.status_code == 400
    ok = client.post("/api/auth/password/reset", json={"email": " Budi@Contoh.com ", "code": code, "new_password": "passwordbaru1"})
    assert ok.status_code == 200
    assert login(client).status_code == 401
    r = login(client, pw="passwordbaru1")
    assert r.status_code == 200
    me = client.get("/api/profile", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert me["email_verified"] is True  # kode dari email membuktikan pemilik email
    # kode hanya sekali pakai
    again = client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": code, "new_password": "passwordlagi1"})
    assert again.status_code == 400


def test_forgot_same_answer_for_unknown_email(client, caplog):
    register(client)
    known = client.post("/api/auth/password/forgot", json={"email": "budi@contoh.com"}).json()
    unknown = client.post("/api/auth/password/forgot", json={"email": "tidakada@contoh.com"}).json()
    assert known == unknown
    assert ask_code(client, caplog, "tidakada@contoh.com") is None


def test_reset_code_locks_after_5_wrong_and_limit_3_per_hour(client, caplog):
    register(client)
    code = ask_code(client, caplog)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": wrong, "new_password": "passwordbaru1"})
    r = client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": code, "new_password": "passwordbaru1"})
    assert r.status_code == 400  # kode terkunci setelah 5 kali salah
    assert ask_code(client, caplog) and ask_code(client, caplog)  # permintaan ke-2 dan ke-3
    assert ask_code(client, caplog) is None  # ke-4 dalam satu jam: tidak dikirim


def test_new_code_cancels_old_code(client, caplog):
    register(client)
    first = ask_code(client, caplog)
    second = ask_code(client, caplog)
    if first != second:
        r = client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": first, "new_password": "passwordbaru1"})
        assert r.status_code == 400
    assert client.post("/api/auth/password/reset", json={"email": "budi@contoh.com", "code": second, "new_password": "passwordbaru1"}).status_code == 200


def test_change_password(client):
    register(client)
    h = {"Authorization": f"Bearer {login(client).json()['access_token']}"}
    assert client.post("/api/auth/password/change", headers=h,
                       json={"current_password": "salah", "new_password": "passwordbaru1"}).status_code == 400
    assert client.post("/api/auth/password/change", headers=h,
                       json={"current_password": "passwordlama1", "new_password": "pendek"}).status_code == 422
    assert client.post("/api/auth/password/change", headers=h,
                       json={"current_password": "passwordlama1", "new_password": "passwordlama1"}).status_code == 400
    assert client.post("/api/auth/password/change", headers=h,
                       json={"current_password": "passwordlama1", "new_password": "passwordbaru1"}).status_code == 200
    assert login(client).status_code == 401 and login(client, pw="passwordbaru1").status_code == 200
