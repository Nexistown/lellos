"""CSRF token gen + verify (síncrono e via dependência)."""
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from source.core.security import (
    CSRF_HEADER,
    CSRF_SESSION_KEY,
    get_csrf_token,
    verify_csrf,
    verify_csrf_form,
)


def _mock_request(method="POST", session=None, header_token=None):
    req = MagicMock()
    req.method = method
    req.session = session if session is not None else {}
    req.headers = {}
    if header_token is not None:
        req.headers[CSRF_HEADER] = header_token
    return req


class TestGetCsrfToken:
    def test_creates_token_when_absent(self):
        req = _mock_request(session={})
        token = get_csrf_token(req)
        assert token
        assert req.session[CSRF_SESSION_KEY] == token

    def test_returns_existing_token(self):
        sess = {CSRF_SESSION_KEY: "abc"}
        req = _mock_request(session=sess)
        assert get_csrf_token(req) == "abc"


class TestVerifyCsrf:
    @pytest.mark.parametrize("method", ["GET", "HEAD", "OPTIONS"])
    async def test_safe_methods_skip(self, method):
        req = _mock_request(method=method)
        await verify_csrf(req)  # não levanta

    async def test_missing_header_blocks(self):
        req = _mock_request(session={CSRF_SESSION_KEY: "x"})
        with pytest.raises(HTTPException) as exc:
            await verify_csrf(req)
        assert exc.value.status_code == 403

    async def test_mismatch_blocks(self):
        req = _mock_request(session={CSRF_SESSION_KEY: "expected"}, header_token="other")
        with pytest.raises(HTTPException) as exc:
            await verify_csrf(req)
        assert exc.value.status_code == 403

    async def test_valid_passes(self):
        req = _mock_request(session={CSRF_SESSION_KEY: "tok"}, header_token="tok")
        await verify_csrf(req)

    async def test_no_session_blocks(self):
        req = _mock_request(session={}, header_token="x")
        with pytest.raises(HTTPException) as exc:
            await verify_csrf(req)
        assert exc.value.status_code == 403


class TestVerifyCsrfForm:
    def test_valid(self):
        req = _mock_request(session={CSRF_SESSION_KEY: "T"})
        verify_csrf_form(req, "T")

    def test_invalid(self):
        req = _mock_request(session={CSRF_SESSION_KEY: "T"})
        with pytest.raises(HTTPException) as exc:
            verify_csrf_form(req, "wrong")
        assert exc.value.status_code == 403
