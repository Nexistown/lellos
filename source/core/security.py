"""Middlewares e helpers de segurança."""
from __future__ import annotations

import hmac
import os
import secrets

from fastapi import HTTPException
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CSRF_SESSION_KEY = "csrf"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class SecurityHeadersMiddleware:
    """ASGI middleware puro — injeta cabeçalhos de segurança em toda resposta.

    Evita BaseHTTPMiddleware (spawn de task quebra pool asyncmy entre loops).
    """

    CSP = (
        "default-src 'self'; "
        "script-src 'self' https://unpkg.com https://static.cloudflareinsights.com 'unsafe-inline' 'unsafe-eval'; "
        "style-src 'self' https://fonts.googleapis.com https://unpkg.com 'unsafe-inline'; "
        "font-src 'self' https://fonts.gstatic.com https://unpkg.com; "
        "img-src 'self' data: https:; "
        "connect-src 'self' https://api.mercadopago.com https://cloudflareinsights.com https://viacep.com.br; "
        "frame-ancestors 'none';"
    )

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        extra: list[tuple[bytes, bytes]] = [
            (b"x-frame-options", b"DENY"),
            (b"x-content-type-options", b"nosniff"),
            (b"referrer-policy", b"strict-origin-when-cross-origin"),
            (b"content-security-policy", self.CSP.encode()),
        ]
        if os.getenv("APP_ENV") == "production":
            extra.append(
                (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
            )

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}
                for key, value in extra:
                    if key not in existing:
                        headers.append((key, value))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_with_headers)


def get_csrf_token(request: Request) -> str:
    """Retorna o token CSRF da session, criando se ausente."""
    token = request.session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        request.session[CSRF_SESSION_KEY] = token
    return token


async def verify_csrf(request: Request) -> None:
    """Dependência para rotas de escrita do admin."""
    if request.method in SAFE_METHODS:
        return
    expected = request.session.get(CSRF_SESSION_KEY, "")
    sent = request.headers.get(CSRF_HEADER, "")
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        raise HTTPException(status_code=403, detail="CSRF token invalido")


def verify_csrf_form(request: Request, token: str) -> None:
    """Validação síncrona usada em rotas que recebem o token via form."""
    expected = request.session.get(CSRF_SESSION_KEY, "")
    if not expected or not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="CSRF token invalido")
