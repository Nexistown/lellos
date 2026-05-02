import json
import logging
from datetime import datetime
from decimal import Decimal

from datalayer.connection import Connection
from fastapi import HTTPException, Request

from source.core.controller import Controller
from source.models.order import Order
from source.support.mercadopago import (
    MercadoPagoError,
    get_payment,
    map_payment_status,
    validate_signature,
    webhook_secret,
)

LOG = logging.getLogger(__name__)


def _parse_paid_at(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _extract_payment_id(query: dict, body: dict) -> str | None:
    if body.get("type") == "payment" and isinstance(body.get("data"), dict):
        pid = body["data"].get("id")
        if pid:
            return str(pid)
    if "data.id" in query:
        return query["data.id"]
    if query.get("type") == "payment" and query.get("id"):
        return query["id"]
    if isinstance(body.get("resource"), str) and body["resource"].isdigit():
        return body["resource"]
    return None


async def _upsert_payment(
    *,
    order_id: int,
    external_id: str,
    status: str,
    amount: Decimal,
    paid_at: datetime | None,
    raw: dict,
) -> None:
    driver = await Connection.driver()
    grammar = Connection.grammar()
    sql, params = grammar.translate(
        """
        INSERT INTO payments
            (order_id, provider, external_id, status, amount, paid_at, raw_payload)
        VALUES (:order_id, 'mercadopago', :external_id, :status, :amount, :paid_at, :raw)
        ON DUPLICATE KEY UPDATE
            status = VALUES(status),
            amount = VALUES(amount),
            paid_at = VALUES(paid_at),
            raw_payload = VALUES(raw_payload)
        """,
        {
            "order_id": order_id,
            "external_id": external_id,
            "status": status,
            "amount": str(amount),
            "paid_at": paid_at,
            "raw": json.dumps(raw, default=str),
        },
    )
    await driver.execute(sql, params)


class Webhook(Controller):
    async def mercadopago(self, request: Request):
        body_bytes = await request.body()
        try:
            body = json.loads(body_bytes) if body_bytes else {}
        except json.JSONDecodeError:
            body = {}
        query = dict(request.query_params)

        payment_id = _extract_payment_id(query, body)
        if not payment_id:
            return {"ok": True, "ignored": "no payment id"}

        secret = await webhook_secret()
        x_sig = request.headers.get("x-signature", "")
        x_req = request.headers.get("x-request-id", "")
        if secret:
            if not validate_signature(
                secret=secret, x_signature=x_sig, x_request_id=x_req, data_id=payment_id
            ):
                raise HTTPException(status_code=401, detail="invalid signature")
        else:
            LOG.warning("mp webhook sem secret configurado — assinatura não validada")

        try:
            payment = await get_payment(payment_id)
        except MercadoPagoError as e:
            LOG.error("falha ao buscar pagamento %s: %s", payment_id, e)
            raise HTTPException(status_code=502, detail="mp api error")

        external_reference = payment.get("external_reference")
        if not external_reference or not str(external_reference).isdigit():
            return {"ok": True, "ignored": "no external_reference"}
        order_id = int(external_reference)

        order = await Order().find("id = :id", id=order_id).fetch()
        if order is None:
            return {"ok": True, "ignored": f"order {order_id} not found"}

        local_payment_status, local_order_status = map_payment_status(payment.get("status", ""))
        amount = Decimal(str(payment.get("transaction_amount") or order.total))
        paid_at = _parse_paid_at(payment.get("date_approved"))

        await _upsert_payment(
            order_id=order_id,
            external_id=str(payment_id),
            status=local_payment_status,
            amount=amount,
            paid_at=paid_at,
            raw=payment,
        )

        if local_order_status and order.status != local_order_status:
            order.status = local_order_status
            await order.save()

        return {"ok": True, "order_id": order_id, "payment_status": local_payment_status}
