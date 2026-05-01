from fastapi import Request

from source.core.controller import Controller


class OrderController(Controller):
    async def index(
        self,
        request: Request,
        status: str | None = None,
        q: str | None = None,
        from_: str | None = None,
        to: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ):
        return {"items": [], "page": page, "page_size": page_size, "total": 0}

    async def show(self, request: Request, id: int):
        return {"id": id}

    async def update(self, request: Request, id: int):
        return {"id": id}
