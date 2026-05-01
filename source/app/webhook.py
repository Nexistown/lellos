from fastapi import Request

from source.core.controller import Controller


class WebhookController(Controller):
    async def mercadopago(self, request: Request):
        return {"ok": True}
