from fastapi import Request

from source.core.controller import Controller


class SummaryController(Controller):
    async def index(self, request: Request):
        return {"today": {}, "month": {}}
