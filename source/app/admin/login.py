import os

from fastapi import Request, Form

from source.boot.config import CONF_SESSION_COOKIE, CONF_SESSION_MAX_AGE
from source.boot.helpers import redirect, get_flashed_messages
from source.core.controller import Controller
from source.core.security import get_csrf_token, verify_csrf_form
from source.models.auth import Auth


class Login(Controller):
    async def show(self, request: Request):
        auth_user = await Auth.user(request)
        if auth_user:
            return redirect("/admin")

        return self._view.render(request, "admin/login.html", {
            "messages": get_flashed_messages(request),
            "csrf_token": get_csrf_token(request),
        })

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

    async def logout(self, request: Request):
        session_id = request.cookies.get(CONF_SESSION_COOKIE)
        await Auth.logout(session_id)

        response = redirect("/admin/login")
        response.delete_cookie(CONF_SESSION_COOKIE, path="/")
        return response
