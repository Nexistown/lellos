from fastapi import Request

from source.core.controller import Controller
from source.models.auth import Auth


class Dashboard(Controller):
    async def index(self, request: Request):
        user = await Auth.user(request)
        ctx = {
            "admin_user": {
                "name": getattr(user, "name", "") if user else "",
                "email": getattr(user, "email", "") if user else "",
            }
        }
        return self._view.render(request, "admin/dash.html", ctx)
