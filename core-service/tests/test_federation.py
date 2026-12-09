"""Skenario wajib dari dokumen Kesepakatan Akun Bersama (sisi Healthify)."""
import base64
import logging
import re
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from app import federation, weather
from app.domain import DayCondition

TEDUH_KEY = Ed25519PrivateKey.generate()
OTHER_KEY = Ed25519PrivateKey.generate()


def _jwk(key, kid):
    x = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"kty": "OKP", "crv": "Ed25519", "kid": kid, "alg": "EdDSA",
            "x": base64.urlsafe_b64encode(x).rstrip(b"=").decode()}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    monkeypatch.setenv("API_KEYS", "kunci-uji")
    monkeypatch.delenv("SMTP_USER", raising=False)
    own = federation.generate_key_lines().splitlines()
    for line in own:
        k, v = line.split("=", 1)
        monkeypatch.setenv(k, v)
    fake = [DayCondition(f"2026-12-0{i+1}", 90.0, 15.0) for i in range(7)]
    monkeypatch.setattr(weather, "fetch_forecast", lambda lat, lon, days=7: fake)
    monkeypatch.setattr(federation, "fetch_jwks",
                        lambda base: {"keys": [_jwk(TEDUH_KEY, "teduh-1")]} if "teduh" in base else {"keys": []})
    federation.clear_cache()
    from app.main import app

    with TestClient(app) as c:
        yield c
    federation.clear_cache()


def teduh_token(email="uji@teduh.example", sub="42", verified=True, **over):
    now = int(time.time())
    claims = {"iss": "teduh", "aud": "healthify", "sub": sub, "email": email, "email_verified": verified,
              "iat": now, "exp": now + 120, "jti": f"{time.time_ns():032x}"}
    claims.update(over)
    key = over.pop("_key", TEDUH_KEY)
    claims.pop("_key", None)
    return jwt.encode(claims, key, algorithm="EdDSA", headers={"kid": "teduh-1"})


def register(client, email="a@b.co", password="rahasia123"):
    client.post("/api/auth/register", json={"email": email, "password": password})
    tok = client.post("/api/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def verify_email_of(client, h, caplog):
    """Ambil kode dari log mode uji lalu verifikasi."""
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        client.post("/api/auth/email/verify/request", headers=h)
    code = re.search(r"kode=(\d{6})", caplog.text).group(1)
    return client.post("/api/auth/email/verify", headers=h, json={"code": code})


# ---------- kunci publik & penerbitan ----------
def test_jwks_is_public_and_ed25519(client):
    keys = client.get("/api/.well-known/jwks.json").json()["keys"]
    assert keys[0]["kty"] == "OKP" and keys[0]["crv"] == "Ed25519" and keys[0]["kid"]


def test_issue_token_requires_consent_then_is_valid(client):
    h = register(client)
    r = client.post("/api/auth/federation-token", headers=h, json={"audience": "teduh"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "NOT_LINKED"

    client.put("/api/auth/federation/consents/teduh", headers=h)
    r = client.post("/api/auth/federation-token", headers=h, json={"audience": "teduh"})
    assert r.status_code == 200 and r.json()["expiresIn"] == 120
    token = r.json()["token"]
    assert jwt.get_unverified_header(token)["alg"] == "EdDSA"
    jwk = client.get("/api/.well-known/jwks.json").json()["keys"][0]
    pub = jwt.PyJWK(jwk).key
    claims = jwt.decode(token, pub, algorithms=["EdDSA"], audience="teduh")
    assert claims["iss"] == "healthify" and claims["exp"] - claims["iat"] == 120
    assert claims["email"] == "a@b.co" and claims["email_verified"] is False
    assert len(claims["jti"]) >= 32


def test_cannot_issue_for_self(client):
    h = register(client)
    r = client.post("/api/auth/federation-token", headers=h, json={"audience": "healthify"})
    assert r.status_code == 422


def test_email_verified_claim_follows_verification(client, caplog):
    h = register(client)
    assert verify_email_of(client, h, caplog).status_code == 200
    client.put("/api/auth/federation/consents/tidurku", headers=h)
    token = client.post("/api/auth/federation-token", headers=h, json={"audience": "tidurku"}).json()["token"]
    assert jwt.decode(token, options={"verify_signature": False})["email_verified"] is True


# ---------- skenario 1: akun baru lewat federasi ----------
def test_new_account_via_federation(client):
    r = client.post("/api/auth/federated", json={"token": teduh_token()})
    body = r.json()
    assert r.status_code == 200 and body["created"] is True and body["linked"] is True
    h = {"Authorization": f"Bearer {body['accessToken']}"}
    status = client.get("/api/auth/federation", headers=h).json()
    assert status["has_password"] is False and status["email_verified"] is False
    assert status["links"][0]["issuer"] == "teduh"
    # login biasa belum bisa sampai kata sandi diatur
    assert client.post("/api/auth/login", json={"email": "uji@teduh.example", "password": "apa-saja-123"}).status_code == 401
    assert client.post("/api/auth/password", headers=h, json={"new_password": "sandibaru123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "uji@teduh.example", "password": "sandibaru123"}).status_code == 200
    # masuk lagi lewat federasi: tautan sudah ada
    again = client.post("/api/auth/federated", json={"token": teduh_token()}).json()
    assert again["created"] is False and again["user"]["id"] == body["user"]["id"]


# ---------- skenario 2: akun lama, email terverifikasi di kedua sisi ----------
def test_existing_verified_account_links_automatically(client, caplog):
    h = register(client, "uji@teduh.example")
    verify_email_of(client, h, caplog)
    r = client.post("/api/auth/federated", json={"token": teduh_token(verified=True)})
    assert r.status_code == 200 and r.json()["created"] is False


# ---------- skenario 3: akun lama, email belum terverifikasi ----------
def test_unverified_account_requires_password_once(client):
    register(client, "uji@teduh.example", "rahasia123")
    token = teduh_token(verified=True)
    r = client.post("/api/auth/federated", json={"token": token})
    assert r.status_code == 409 and r.json()["error"]["code"] == "LINK_REQUIRES_PASSWORD"
    wrong = client.post("/api/auth/federated", json={"token": token, "password": "salahsalah"})
    assert wrong.status_code == 409
    ok = client.post("/api/auth/federated", json={"token": token, "password": "rahasia123"})
    assert ok.status_code == 200
    # setelah tertaut, berikutnya otomatis tanpa kata sandi
    assert client.post("/api/auth/federated", json={"token": teduh_token(verified=False)}).status_code == 200


def test_unverified_token_email_requires_password(client, caplog):
    h = register(client, "uji@teduh.example")
    verify_email_of(client, h, caplog)
    r = client.post("/api/auth/federated", json={"token": teduh_token(verified=False)})
    assert r.json()["error"]["code"] == "LINK_REQUIRES_PASSWORD"


def test_link_conflict(client):
    register(client, "uji@teduh.example", "rahasia123")
    client.post("/api/auth/federated", json={"token": teduh_token(sub="42"), "password": "rahasia123"})
    r = client.post("/api/auth/federated", json={"token": teduh_token(sub="99"), "password": "rahasia123"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "LINK_CONFLICT"


# ---------- skenario 4: token rusak ----------
def test_replayed_token_rejected(client):
    token = teduh_token()
    assert client.post("/api/auth/federated", json={"token": token}).status_code == 200
    r = client.post("/api/auth/federated", json={"token": token})
    assert r.status_code == 401 and r.json()["error"]["code"] == "TOKEN_REPLAYED"


@pytest.mark.parametrize("bad", [
    lambda: teduh_token(exp=int(time.time()) - 120, iat=int(time.time()) - 240),   # kedaluwarsa
    lambda: teduh_token(aud="tidurku"),                                              # aud salah
    lambda: teduh_token(exp=int(time.time()) + 600),                                 # berlaku > 120 detik
    lambda: teduh_token(_key=OTHER_KEY),                                             # tanda tangan salah
    lambda: teduh_token(iss="healthify"),                                            # iss diri sendiri
    lambda: teduh_token(email="bukan-email"),                                        # email tidak sah
    lambda: jwt.encode({"iss": "teduh", "aud": "healthify", "sub": "1", "email": "x@y.co",
                        "iat": int(time.time()), "exp": int(time.time()) + 60, "jti": "a" * 32},
                       None, algorithm="none"),                                          # alg none
    lambda: jwt.encode({"iss": "teduh", "aud": "healthify", "sub": "1", "email": "x@y.co",
                        "iat": int(time.time()), "exp": int(time.time()) + 60, "jti": "a" * 32},
                       "rahasia-bersama", algorithm="HS256"),                            # HS256
])
def test_invalid_tokens_rejected(client, bad):
    r = client.post("/api/auth/federated", json={"token": bad()})
    assert r.status_code == 401 and r.json()["error"]["code"] == "TOKEN_INVALID"


def test_issuer_unavailable(client, monkeypatch):
    def boom(base):
        raise federation.httpx.ConnectError("mati")
    monkeypatch.setattr(federation, "fetch_jwks", boom)
    federation.clear_cache()
    r = client.post("/api/auth/federated", json={"token": teduh_token()})
    assert r.status_code == 503 and r.json()["error"]["code"] == "ISSUER_UNAVAILABLE"


def test_rate_limited(client):
    codes = [client.post("/api/auth/federated", json={"token": teduh_token(_key=OTHER_KEY)}).status_code
             for _ in range(11)]
    assert codes[-1] == 429


# ---------- skenario 5: pemutusan tautan ----------
def test_unlink_then_no_consent(client):
    body = client.post("/api/auth/federated", json={"token": teduh_token()}).json()
    h = {"Authorization": f"Bearer {body['accessToken']}"}
    assert client.delete("/api/auth/federation/link", headers=h).status_code == 204
    assert client.get("/api/auth/federation", headers=h).json()["links"] == []
    # tanpa persetujuan, Healthify tidak menerbitkan token untuk Teduh
    r = client.post("/api/auth/federation-token", headers=h, json={"audience": "teduh"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "NOT_LINKED"


# ---------- verifikasi email ----------
def test_verification_code_single_use_and_attempt_limit(client, caplog):
    h = register(client)
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        client.post("/api/auth/email/verify/request", headers=h)
    code = re.search(r"kode=(\d{6})", caplog.text).group(1)
    wrong = "000000" if code != "000000" else "111111"
    assert client.post("/api/auth/email/verify", headers=h, json={"code": wrong}).status_code == 400
    assert client.post("/api/auth/email/verify", headers=h, json={"code": code}).status_code == 200
    assert client.post("/api/auth/email/verify", headers=h, json={"code": code}).status_code == 400
    assert client.get("/api/profile", headers=h).json()["email_verified"] is True


def test_verification_link_token(client, caplog):
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        register(client)
    token = re.search(r"token=([\w-]+)", caplog.text).group(1)
    assert client.post("/api/auth/email/verify", json={"token": token}).status_code == 200
    assert client.post("/api/auth/email/verify", json={"token": token}).status_code == 400
    assert client.post("/api/auth/email/verify", json={"token": "x" * 43}).status_code == 400


def test_code_burns_after_five_wrong(client, caplog):
    h = register(client)
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        client.post("/api/auth/email/verify/request", headers=h)
    code = re.search(r"kode=(\d{6})", caplog.text).group(1)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        client.post("/api/auth/email/verify", headers=h, json={"code": wrong})
    assert client.post("/api/auth/email/verify", headers=h, json={"code": code}).status_code == 400


def test_code_requires_login(client):
    assert client.post("/api/auth/email/verify", json={"code": "123456"}).status_code == 401


def test_verify_request_always_202_and_limited(client, caplog):
    h = register(client)  # pendaftaran = permintaan pertama
    with caplog.at_level(logging.INFO, logger="healthify.mailer"):
        caplog.clear()
        for _ in range(4):
            assert client.post("/api/auth/email/verify/request", headers=h).status_code == 202
    assert caplog.text.count("[email-dev]") == 2  # 3 per jam termasuk saat daftar
