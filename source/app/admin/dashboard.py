from fastapi import Request

from source.core.controller import Controller


class DashboardController(Controller):
    async def index(self, request: Request):
        return self._view.render(request, "admin/dash.html")
