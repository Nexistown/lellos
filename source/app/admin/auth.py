from fastapi import Request, Form
from fastapi.responses import RedirectResponse

from source.boot.config import CONF_SESSION_COOKIE, CONF_SESSION_MAX_AGE
from source.core.controller import Controller


class AuthController(Controller):
    async def show(self, request: Request):
        return self._view.render(request, "admin/login.html")

    async def login(
        self,
        request: Request,
        email: str = Form(...),
        password: str = Form(...),
    ):
        token = "stub-session-token"
        response = RedirectResponse(url="/admin", status_code=303)
        response.set_cookie(
            key=CONF_SESSION_COOKIE,
            value=token,
            max_age=CONF_SESSION_MAX_AGE,
            httponly=True,
            secure=False,
            samesite="lax",
            path="/",
        )
        return response

    async def logout(self, request: Request):
        response = RedirectResponse(url="/admin/login", status_code=303)
        response.delete_cookie(CONF_SESSION_COOKIE, path="/")
        return response
