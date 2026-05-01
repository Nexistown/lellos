from fastapi import Request

from source.core.controller import Controller


class Web(Controller):
    async def index(self, request: Request):
        return self._view.render(request, "web/catalog.html")

    async def confirm(self, request: Request, order_id: int):
        return self._view.render(request, "web/confirm-purchase.html")

    async def checkout(self, request: Request):
        return {"order_id": 0, "init_point": "", "preference_id": ""}
