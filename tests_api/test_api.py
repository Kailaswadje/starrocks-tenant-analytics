import time
import jwt
from fastapi.testclient import TestClient

from api import main

client = TestClient(main.app)
SECRET = main.JWT_SECRET


def token(tenant="acme", exp_offset=3600, secret=SECRET, **extra):
    now = int(time.time())
    claims = {"sub": "u", "iat": now, "exp": now + exp_offset, **extra}
    if tenant is not None:
        claims["tenant_id"] = tenant
    return jwt.encode(claims, secret, algorithm="HS256")


def auth(t):
    return {"Authorization": f"Bearer {t}"}


def fake_query(calls):
    def _run(sql, params=()):
        calls.append((sql, params))
        return [{"tenant_id": params[0], "x": 1}]
    return _run


def test_health_needs_no_token():
    assert client.get("/health").json() == {"status": "ok"}


def test_missing_token_401():
    assert client.get("/v1/revenue/monthly").status_code == 401


def test_wrong_secret_401():
    r = client.get("/v1/revenue/monthly", headers=auth(token(secret="not-the-secret")))
    assert r.status_code == 401


def test_expired_token_401():
    r = client.get("/v1/revenue/monthly", headers=auth(token(exp_offset=-10)))
    assert r.status_code == 401


def test_token_without_tenant_403():
    r = client.get("/v1/revenue/monthly", headers=auth(token(tenant=None)))
    assert r.status_code == 403


def test_bad_tenant_value_403():
    r = client.get("/v1/revenue/monthly", headers=auth(token(tenant="acme' OR '1'='1")))
    assert r.status_code == 403


def test_query_uses_tenant_from_token(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "run_query", fake_query(calls))
    r = client.get("/v1/revenue/monthly", headers=auth(token("acme")))
    assert r.status_code == 200
    assert r.json()["tenant"] == "acme"
    sql, params = calls[0]
    assert "tenant_id = %s" in sql
    assert params[0] == "acme"


def test_tenant_in_query_string_is_ignored(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "run_query", fake_query(calls))
    r = client.get("/v1/revenue/monthly?tenant=globex&tenant_id=globex", headers=auth(token("acme")))
    assert r.status_code == 200
    assert r.json()["tenant"] == "acme"
    assert calls[0][1][0] == "acme"


def test_top_customers_filters_by_tenant(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "run_query", fake_query(calls))
    r = client.get("/v1/customers/top?limit=3", headers=auth(token("globex")))
    assert r.status_code == 200
    sql, params = calls[0]
    assert "tenant_id = %s" in sql
    assert params == ("globex", 3)


def test_limit_is_validated():
    r = client.get("/v1/customers/top?limit=1000", headers=auth(token("acme")))
    assert r.status_code == 422
