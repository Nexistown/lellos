from fastapi import Request

from source.core.controller import Controller


class ReportController(Controller):
    async def weekly(self, request: Request):
        return {"days": []}

    async def categories(self, request: Request):
        return []

    async def top(self, request: Request):
        return []
