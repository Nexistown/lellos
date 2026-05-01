from fastapi import Request

from source.core.controller import Controller


class SettingController(Controller):
    async def show(self, request: Request):
        return {}

    async def update(self, request: Request):
        return {}
