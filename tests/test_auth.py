"""Login must fail closed and cover every private route."""

from datetime import timedelta

import pytest

from job_hunt.auth import service
from job_hunt.clock import utcnow
from job_hunt.db import session_scope

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def _auth_on(monkeypatch):
    monkeypatch.delenv("JOBOS_AUTH_DISABLED", raising=False)
    service.login_throttle.reset()


@pytest.fixture
def with_password(api):
    with session_scope() as s:
        service.set_password(s, PASSWORD)
    return api


def test_every_api_route_requires_login(with_password):
    paths = with_password.get("/openapi.json").json()["paths"]
    checked = 0
    for path, methods in paths.items():
        if path.startswith("/api/auth/") or path in {"/healthz", "/readyz"}:
            continue
        for method in methods:
            url = path.replace("{", "").replace("}", "")
            assert with_password.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked > 30


def test_no_password_means_no_access(api):
    r = api.get("/api/jobs")
    assert r.status_code == 503
    assert "set-password" in r.json()["detail"]
    assert api.post("/api/auth/login", json={"password": "x"}).status_code == 503
    assert api.get("/api/auth/status").json() == {"configured": False, "authenticated": False}


def test_login_logout(with_password):
    c = with_password
    assert c.post("/api/auth/login", json={"password": "wrong"}).status_code == 401
    r = c.post("/api/auth/login", json={"password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert c.get("/api/jobs").status_code == 200

    stolen = c.cookies["jobos_session"]
    assert c.post("/api/auth/logout").status_code == 204
    c.cookies.set("jobos_session", stolen)
    assert c.get("/api/jobs").status_code == 401, "logout must end the session on the server"


def test_secure_cookie_flag(with_password, monkeypatch):
    monkeypatch.setenv("JOBOS_COOKIE_SECURE", "1")
    r = with_password.post("/api/auth/login", json={"password": PASSWORD})
    assert "; secure" in r.headers["set-cookie"].lower()


def test_changing_password_signs_everyone_out(with_password):
    with_password.post("/api/auth/login", json={"password": PASSWORD})
    with session_scope() as s:
        service.set_password(s, "another long password")
    assert with_password.get("/api/jobs").status_code == 401


def test_sessions_expire_and_tokens_are_not_stored(with_password):
    from sqlalchemy import select

    from job_hunt.models import AuthSession

    with session_scope() as s:
        token = service.create_session(s)
    with session_scope() as s:
        assert service.session_is_valid(s, token)
        later = utcnow() + service.SESSION_LIFETIME + timedelta(seconds=1)
        assert not service.session_is_valid(s, token, later)
        assert token not in s.scalars(select(AuthSession.token_hash)).all()


def test_guessing_is_throttled(with_password):
    for _ in range(10):
        assert with_password.post("/api/auth/login", json={"password": "no"}).status_code == 401
    r = with_password.post("/api/auth/login", json={"password": PASSWORD})
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0


def test_short_passwords_are_refused(api):
    with session_scope() as s, pytest.raises(ValueError, match="at least 12"):
        service.set_password(s, "short")


def test_health_is_public(api):
    assert api.get("/healthz").json() == {"status": "ok"}
    assert api.get("/readyz").json() == {"status": "ready"}
