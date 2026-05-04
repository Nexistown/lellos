"""Headers de segurança injetados em qualquer resposta."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from source.core.security import SecurityHeadersMiddleware


def _app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/ping")
    def ping():
        return {"ok": True}

    return app


def test_headers_in_dev():
    with TestClient(_app()) as c:
        resp = c.get("/ping")
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert "Referrer-Policy" in resp.headers
    assert "Content-Security-Policy" in resp.headers
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]
    # HSTS só em prod
    assert "Strict-Transport-Security" not in resp.headers


def test_hsts_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    with TestClient(_app()) as c:
        resp = c.get("/ping")
    assert "max-age=" in resp.headers["Strict-Transport-Security"]
