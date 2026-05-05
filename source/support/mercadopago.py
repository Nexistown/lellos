from __future__ import annotations

import hashlib
import hmac
import logging
from decimal import Decimal
from typing import Any

import httpx

from source.models.setting import Setting
from source.support.checkout import PricedItem

LOG = logging.getLogger(__name__)


class MercadoPagoError(RuntimeError):
    pass


class MercadoPago:
    API_URL = "https://api.mercadopago.com"

    def __init__(self, token: str) -> None:
        self._token: str = token
        self._endpoint: str | None = None
        self._payload: dict | None = None
        self._callback: dict[str, Any] = {}

    @classmethod
    async def create(cls) -> "MercadoPago":
        token = await Setting().find_setting("mp_access_token", "")
        if not token:
            raise MercadoPagoError("mp_access_token não configurado em settings")
        return cls(token)

    async def create_preference(
        self,
        *,
        order_id: int,
        priced: list[PricedItem],
        delivery_fee: Decimal,
        payer_name: str,
        payer_phone: str,
        success_url: str,
    ) -> "MercadoPago":
        items = self._items_payload(priced)
        if delivery_fee > 0:
            items.append(
                {
                    "title": "Taxa de entrega",
                    "quantity": 1,
                    "unit_price": float(delivery_fee),
                    "currency_id": "BRL",
                }
            )

        payload: dict[str, Any] = {
            "items": items,
            "external_reference": str(order_id),
            "back_urls": {"success": success_url, "failure": success_url, "pending": success_url},
            "auto_return": "approved",
            "payer": {"name": payer_name, "phone": {"number": payer_phone}},
        }
        notify = await Setting().find_setting("mp_notification_url", "")
        if notify:
            payload["notification_url"] = notify

        self._endpoint = "/checkout/preferences"
        self._payload = payload
        await self._post()
        return self

    async def get_payment(self, payment_id: str) -> "MercadoPago":
        self._endpoint = f"/v1/payments/{payment_id}"
        self._payload = None
        await self._get()
        return self

    def callback(self) -> dict[str, Any]:
        return self._callback

    def preference_result(self) -> dict[str, str]:
        data = self._callback
        return {
            "preference_id": data.get("id", ""),
            "init_point": data.get("init_point") or data.get("sandbox_init_point", ""),
        }

    @staticmethod
    def validate_signature(
        *,
        secret: str,
        x_signature: str,
        x_request_id: str,
        data_id: str,
    ) -> bool:
        """Valida cabeçalho x-signature: `ts=<unix>,v1=<sha256-hmac>` sobre
        `id:<data.id>;request-id:<x-request-id>;ts:<ts>;`."""
        if not secret or not x_signature:
            return False
        parts: dict[str, str] = {}
        for chunk in x_signature.split(","):
            if "=" in chunk:
                k, v = chunk.strip().split("=", 1)
                parts[k.strip()] = v.strip()
        ts = parts.get("ts")
        v1 = parts.get("v1")
        if not ts or not v1:
            return False
        manifest = f"id:{data_id};request-id:{x_request_id};ts:{ts};"
        digest = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(digest, v1)

    @staticmethod
    def map_payment_status(mp_status: str) -> tuple[str, str | None]:
        s = (mp_status or "").lower()
        if s == "approved":
            return ("approved", "pago")
        if s == "rejected":
            return ("rejected", "cancelado")
        if s == "cancelled":
            return ("cancelled", "cancelado")
        if s == "refunded":
            return ("refunded", "cancelado")
        return ("pending", None)

    @staticmethod
    async def webhook_secret() -> str:
        return await Setting().find_setting("mp_webhook_secret", "")

    @staticmethod
    def _items_payload(priced: list[PricedItem]) -> list[dict[str, Any]]:
        out = []
        for p in priced:
            title = p.product["name"]
            if p.half_product:
                title = f"{title} / {p.half_product['name']}"
            if p.size:
                title = f"{title} ({p.size['label']})"
            if p.edge:
                title = f"{title} · borda {p.edge['name']}"
            out.append(
                {
                    "title": title[:256],
                    "quantity": p.qty,
                    "unit_price": float(p.unit_price),
                    "currency_id": "BRL",
                }
            )
        return out

    async def _post(self) -> None:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{self.API_URL}{self._endpoint}",
                json=self._payload,
                headers={"Authorization": f"Bearer {self._token}"},
            )
        self._handle_response(resp)

    async def _get(self) -> None:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{self.API_URL}{self._endpoint}",
                headers={"Authorization": f"Bearer {self._token}"},
            )
        self._handle_response(resp)

    def _handle_response(self, resp: httpx.Response) -> None:
        if resp.status_code >= 400:
            LOG.error("mp %s failed status=%s body=%s", self._endpoint, resp.status_code, resp.text)
            raise MercadoPagoError(f"mp {self._endpoint} failed: {resp.status_code}")
        self._callback = resp.json()
