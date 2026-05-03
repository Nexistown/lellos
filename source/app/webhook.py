import json
import logging
from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException, Request

from source.core.controller import Controller
from source.models.order import Order
from source.models.payment import Payment
from source.support.mercadopago import MercadoPago, MercadoPagoError
from source.support.telegram import (
    Telegram,
    TelegramError,
    payment_approved_message,
    payment_failed_message,
)

logger = logging.getLogger(__name__)


class Webhook(Controller):
    async def mercadopago(self, request: Request):
        body = await self._read_json(request)
        query = dict(request.query_params)

        payment_id = self._extract_payment_id(query, body)
        if not payment_id:
            return {"ok": True, "ignored": "no payment id"}

        await self._verify_signature(request, payment_id)

        try:
            mp = await (await MercadoPago.create()).get_payment(payment_id)
        except MercadoPagoError as e:
            logger.error("falha ao buscar pagamento %s: %s", payment_id, e)
            raise HTTPException(status_code=502, detail="mp api error")

        payment = mp.callback()
        external_reference = payment.get("external_reference")
        if not external_reference or not str(external_reference).isdigit():
            return {"ok": True, "ignored": "no external_reference"}
        order_id = int(external_reference)

        order = await Order().find("id = :id", id=order_id).fetch()
        if order is None:
            return {"ok": True, "ignored": f"order {order_id} not found"}

        local_payment_status, local_order_status = MercadoPago.map_payment_status(
            payment.get("status", "")
        )
        amount = Decimal(str(payment.get("transaction_amount") or order.total))
        paid_at = self._parse_paid_at(payment.get("date_approved"))

        await self._upsert_payment(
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
            await self._notify_admin_payment(
                order_id=order_id,
                amount=amount,
                payment_status=local_payment_status,
            )

        return {"ok": True, "order_id": order_id, "payment_status": local_payment_status}

    @staticmethod
    async def _notify_admin_payment(
        *, order_id: int, amount: Decimal, payment_status: str
    ) -> None:
        if payment_status == "approved":
            text = payment_approved_message(order_id=order_id, amount=amount)
        elif payment_status in ("rejected", "cancelled", "refunded"):
            text = payment_failed_message(
                order_id=order_id, amount=amount, status=payment_status
            )
        else:
            return

        try:
            tg = await Telegram.create()
            await tg.send_message(text)
        except TelegramError as e:
            logger.warning("telegram webhook nao enviado (config): %s", e)
        except Exception as e:
            logger.exception("telegram webhook falhou: %s", e)

    @staticmethod
    async def _read_json(request: Request) -> dict:
        body_bytes = await request.body()
        try:
            return json.loads(body_bytes) if body_bytes else {}
        except json.JSONDecodeError:
            return {}

    @staticmethod
    async def _verify_signature(request: Request, payment_id: str) -> None:
        secret = await MercadoPago.webhook_secret()
        if not secret:
            logger.warning("mp webhook sem secret configurado — assinatura não validada")
            return
        ok = MercadoPago.validate_signature(
            secret=secret,
            x_signature=request.headers.get("x-signature", ""),
            x_request_id=request.headers.get("x-request-id", ""),
            data_id=payment_id,
        )
        if not ok:
            raise HTTPException(status_code=401, detail="invalid signature")

    @staticmethod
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

    @staticmethod
    def _parse_paid_at(raw: str | None) -> datetime | None:
        if not raw:
            return None
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None

    @staticmethod
    async def _upsert_payment(
        *,
        order_id: int,
        external_id: str,
        status: str,
        amount: Decimal,
        paid_at: datetime | None,
        raw: dict,
    ) -> None:
        existing = await (
            Payment()
            .find("provider = :p AND external_id = :e", p="mercadopago", e=external_id)
            .fetch()
        )
        raw_json = json.dumps(raw, default=str)
        if existing is not None:
            existing.status = status
            existing.amount = str(amount)
            existing.paid_at = paid_at
            existing.raw_payload = raw_json
            await existing.save()
            return

        payment = Payment()
        payment._timestamps = False
        payment.order_id = order_id
        payment.provider = "mercadopago"
        payment.external_id = external_id
        payment.status = status
        payment.amount = str(amount)
        payment.paid_at = paid_at
        payment.raw_payload = raw_json
        await payment.save()
