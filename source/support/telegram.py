"""Notificações via Telegram Bot API."""
from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import httpx

from source.boot.helpers import format_brl
from source.models.setting import Setting

LOG = logging.getLogger(__name__)


class TelegramError(RuntimeError):
    pass


class Telegram:
    API_URL = "https://api.telegram.org"

    def __init__(self, bot_token: str, chat_id: str) -> None:
        self._bot_token: str = bot_token
        self._chat_id: str = chat_id
        self._callback: dict[str, Any] = {}

    @classmethod
    async def create(cls) -> "Telegram":
        bot_token = await Setting().find_setting("telegram_bot_token", "")
        chat_id = await Setting().find_setting("telegram_chat_id", "")
        if not bot_token or not chat_id:
            raise TelegramError(
                "telegram_bot_token ou telegram_chat_id não configurados em settings"
            )
        return cls(bot_token, chat_id)

    async def send_message(self, text: str, parse_mode: str = "HTML") -> "Telegram":
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{self.API_URL}/bot{self._bot_token}/sendMessage",
                json={
                    "chat_id": self._chat_id,
                    "text": text,
                    "parse_mode": parse_mode,
                    "disable_web_page_preview": True,
                },
            )
        self._handle_response(resp)
        return self

    def callback(self) -> dict[str, Any]:
        return self._callback

    def _handle_response(self, resp: httpx.Response) -> None:
        if resp.status_code >= 400:
            LOG.error("telegram send failed status=%s body=%s", resp.status_code, resp.text)
            raise TelegramError(f"telegram send failed: {resp.status_code}")
        self._callback = resp.json()

    @staticmethod
    def order_created(
        *,
        order_id: int,
        customer_name: str,
        customer_phone: str,
        items: list[dict],
        subtotal: Decimal,
        delivery_fee: Decimal,
        total: Decimal,
    ) -> str:
        lines = [
            f"🆕 <b>Novo pedido #{order_id}</b>",
            f"👤 {customer_name} — {customer_phone}",
            "",
            "<b>Itens:</b>",
        ]
        for it in items:
            lines.append(f"  • {it['name']} x{it['qty']} — {format_brl(it['subtotal'])}")
        lines += [
            "",
            f"Subtotal: {format_brl(subtotal)}",
            f"Taxa entrega: {format_brl(delivery_fee)}",
            f"<b>Total: {format_brl(total)}</b>",
            "",
            "⚠️ <i>Pagamento pendente — aguardando confirmação MP</i>",
        ]
        return "\n".join(lines)

    @staticmethod
    def payment_approved(*, order_id: int, amount: Decimal) -> str:
        return (
            f"✅ <b>Pagamento confirmado</b>\n"
            f"Pedido #{order_id}\n"
            f"Valor: {format_brl(amount)}"
        )

    @staticmethod
    def payment_failed(*, order_id: int, amount: Decimal, status: str) -> str:
        return (
            f"❌ <b>Pagamento {status}</b>\n"
            f"Pedido #{order_id}\n"
            f"Valor: {format_brl(amount)}"
        )
