from fastapi import Request, UploadFile, File

from source.core.controller import Controller


class ProductController(Controller):
    async def index(
        self,
        request: Request,
        category: str | None = None,
        q: str | None = None,
        active: str = "true",
    ):
        return []

    async def store(self, request: Request):
        return {"id": 0}

    async def update(self, request: Request, id: int):
        return {"id": id}

    async def destroy(self, request: Request, id: int):
        return None

    async def image(self, request: Request, id: int, file: UploadFile = File(...)):
        return {"id": id, "image_url": ""}
