from fastapi import Request

from source.core.controller import Controller


class MenuController(Controller):
    async def index(self, request: Request):
        return {"categories": [], "image_palettes": {}}
