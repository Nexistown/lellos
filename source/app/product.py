from fastapi import Request

from source.core.controller import Controller


class ProductController(Controller):
    async def index(self, request: Request, category: str | None = None):
        return []
