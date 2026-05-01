from fastapi import Request

from source.core.controller import Controller


class BusinessHourController(Controller):
    async def index(self, request: Request):
        return []

    async def update(self, request: Request):
        return []
