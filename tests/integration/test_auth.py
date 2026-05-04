"""Auth: login OK/fail, expiração de session, middleware bloqueando /admin/*."""
import datetime
import re

import pytest


pytestmark = pytest.mark.integration


CSRF_RE = re.compile(r'name="csrf_token"\s+value="([^"]+)"')


def _login(client, email: str, password: str):
    show = client.get("/admin/login")
    assert show.status_code == 200
    m = CSRF_RE.search(show.text)
    assert m, "csrf_token não encontrado no formulário de login"
    csrf = m.group(1)
    return client.post(
        "/admin/login",
        data={"email": email, "password": password, "csrf_token": csrf},
        follow_redirects=False,
    )


async def test_login_ok_sets_cookie(client, admin_user):
    resp = _login(client, admin_user["email"], admin_user["password"])
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin"
    assert "admin_session" in resp.cookies


async def test_login_wrong_password(client, admin_user):
    resp = _login(client, admin_user["email"], "Errada@123")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin/login"
    assert "admin_session" not in resp.cookies


async def test_login_invalid_email_redirects(client, seed_baseline):
    show = client.get("/admin/login")
    csrf = CSRF_RE.search(show.text).group(1)
    resp = client.post(
        "/admin/login",
        data={"email": "nope@nope.com", "password": "Senha@Forte1", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin/login"


async def test_login_missing_csrf_blocks(client, seed_baseline):
    resp = client.post(
        "/admin/login",
        data={"email": "x@y.com", "password": "Senha@Forte1"},
        follow_redirects=False,
    )
    assert resp.status_code == 403


async def test_admin_without_session_redirects(client, seed_baseline):
    resp = client.get("/admin", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin/login"


async def test_admin_with_valid_session_passes(client, admin_user):
    resp = _login(client, admin_user["email"], admin_user["password"])
    assert "admin_session" in resp.cookies

    follow = client.get("/admin", follow_redirects=False)
    assert follow.status_code == 200


async def test_session_expired_blocks(client, admin_user):
    """Cria sessão expirada manualmente e verifica que middleware bloqueia."""
    from source.boot.config import CONF_SESSION_COOKIE
    from source.models.session import Session

    s = Session()
    s.user_id = admin_user["id"]
    s.session_id = "expired-session-token-xxx"
    s.expires_at = datetime.datetime.now() - datetime.timedelta(hours=1)
    s.ip_address = "127.0.0.1"
    s.user_agent = "test"
    await s.save()

    client.cookies.set(CONF_SESSION_COOKIE, "expired-session-token-xxx")
    resp = client.get("/admin", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/admin/login"


async def test_admin_api_csrf_required(client, admin_user):
    """Mesmo logado, PATCH sem header CSRF é bloqueado."""
    _login(client, admin_user["email"], admin_user["password"])
    resp = client.patch("/admin/api/settings", json={"values": {"x": "1"}})
    assert resp.status_code == 403
