import os

from fastapi import Request, Form, HTTPException
from pydantic import BaseModel

from source.boot.config import CONF_SESSION_COOKIE, CONF_SESSION_MAX_AGE
from source.boot.helpers import redirect, get_flashed_messages, passwd, passwd_verify, is_password_valid
from source.core.controller import Controller
from source.core.limiter import limiter
from source.core.security import get_csrf_token, verify_csrf_form
from source.models.auth import Auth


class ChangePasswordPayload(BaseModel):
    current_password: str
    new_password: str


class Login(Controller):
    async def show(self, request: Request):
        auth_user = await Auth.user(request)
        if auth_user:
            return redirect("/admin")

        return self._view.render(request, "admin/login.html", {
            "messages": get_flashed_messages(request),
            "csrf_token": get_csrf_token(request),
        })

    @limiter.limit("5/minute")
    async def login(
            self,
            request: Request,
            email: str = Form(...),
            password: str = Form(...),
            csrf_token: str = Form(""),
    ):
        verify_csrf_form(request, csrf_token)
        auth = Auth()
        session_id = await auth.login(request, email, password, "admin")
        if not session_id:
            auth.message().flash(request)
            return redirect("/admin/login")

        return redirect("/admin", {
            "key": CONF_SESSION_COOKIE,
            "value": session_id,
            "max_age": CONF_SESSION_MAX_AGE,
            "httponly": True,
            "secure": True if os.getenv("APP_ENV") == "production" else False,
            "samesite": "lax",
            "path": "/",
        })

    async def change_password(self, request: Request, payload: ChangePasswordPayload):
        user = await Auth.user(request)
        if not user:
            raise HTTPException(status_code=401, detail="Não autenticado.")

        if not passwd_verify(payload.current_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Senha atual incorreta.")

        valid, errors = is_password_valid(payload.new_password)
        if not valid:
            raise HTTPException(status_code=422, detail="; ".join(errors))

        user.password_hash = passwd(payload.new_password)
        await user.save()
        return {"ok": True}

    async def logout(self, request: Request):
        session_id = request.cookies.get(CONF_SESSION_COOKIE)
        await Auth.logout(session_id)

        response = redirect("/admin/login")
        response.delete_cookie(CONF_SESSION_COOKIE, path="/")
        return response
