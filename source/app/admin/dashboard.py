from fastapi import Request

from source.core.controller import Controller
from source.core.security import get_csrf_token
from source.models.auth import Auth


class Dashboard(Controller):
    async def index(self, request: Request):
        user = await Auth.user(request)
        ctx = {
            "admin_user": {
                "avatar": user.name[0].upper(),
                "name": user.name,
                "email": user.email,
            },
            "csrf_token": get_csrf_token(request),
        }
        return self._view.render(request, "admin/dash.html", ctx)
