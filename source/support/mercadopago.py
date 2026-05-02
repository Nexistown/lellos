"""Integração Mercado Pago: criação de preferência, fetch de pagamento, validação de assinatura."""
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
MP_API = "https://api.mercadopago.com"


class MercadoPagoError(RuntimeError):
    pass


def _items_to_mp_payload(priced: list[PricedItem]) -> list[dict[str, Any]]:
    out = []
    for p in priced:
        title = p.product["name"]
        if p.half_product:
            title = f"{title} / {p.half_product['name']}"
        if p.size:
            title = f"{title} ({p.size['label']})"
        out.append(
            {
                "title": title[:256],
                "quantity": p.qty,
                "unit_price": float(p.unit_price),
                "currency_id": "BRL",
            }
        )
    return out


async def _access_token() -> str:
    token = await Setting().find_setting("mp_access_token", "")
    if not token:
        raise MercadoPagoError("mp_access_token não configurado em settings")
    return token


async def create_preference(
    *,
    order_id: int,
    priced: list[PricedItem],
    delivery_fee: Decimal,
    payer_name: str,
    payer_phone: str,
    success_url: str,
) -> dict[str, str]:
    token = await _access_token()
    items = _items_to_mp_payload(priced)
    if delivery_fee > 0:
        items.append(
            {"title": "Taxa de entrega", "quantity": 1, "unit_price": float(delivery_fee), "currency_id": "BRL"}
        )

    payload = {
        "items": items,
        "external_reference": str(order_id),
        "back_urls": {"success": success_url, "failure": success_url, "pending": success_url},
        "auto_return": "approved",
        "payer": {"name": payer_name, "phone": {"number": payer_phone}},
        "notification_url": None,
    }
    notify = await Setting().find_setting("mp_notification_url", "")
    if notify:
        payload["notification_url"] = notify
    else:
        payload.pop("notification_url")

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{MP_API}/checkout/preferences",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
    if resp.status_code >= 400:
        LOG.error("mp create_preference failed status=%s body=%s", resp.status_code, resp.text)
        raise MercadoPagoError(f"mp create_preference failed: {resp.status_code}")
    data = resp.json()
    return {
        "preference_id": data.get("id", ""),
        "init_point": data.get("init_point") or data.get("sandbox_init_point", ""),
    }


async def get_payment(payment_id: str) -> dict[str, Any]:
    token = await _access_token()
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{MP_API}/v1/payments/{payment_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
    if resp.status_code >= 400:
        raise MercadoPagoError(f"mp get_payment failed: {resp.status_code}")
    return resp.json()


def validate_signature(
    *,
    secret: str,
    x_signature: str,
    x_request_id: str,
    data_id: str,
) -> bool:
    """Valida cabeçalho x-signature conforme docs MP.

    Formato: `ts=<unix>,v1=<sha256-hmac>` sobre
    `id:<data.id>;request-id:<x-request-id>;ts:<ts>;`
    """
    if not secret or not x_signature:
        return False
    parts = {}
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


def map_payment_status(mp_status: str) -> tuple[str, str | None]:
    """Retorna (payment_status, order_status?). order_status None = sem mudança."""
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


async def webhook_secret() -> str:
    return await Setting().find_setting("mp_webhook_secret", "")
