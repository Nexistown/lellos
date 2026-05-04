"""Formatadores estáticos do Telegram — sem rede."""
from decimal import Decimal

from source.support.telegram import Telegram


def test_order_created_format():
    msg = Telegram.order_created(
        order_id=42,
        customer_name="Foo Bar",
        customer_phone="11999998888",
        items=[{"name": "Coca", "qty": 2, "subtotal": Decimal("20.00")}],
        subtotal=Decimal("20.00"),
        delivery_fee=Decimal("5.00"),
        total=Decimal("25.00"),
    )
    assert "Novo pedido #42" in msg
    assert "Foo Bar" in msg
    assert "Coca" in msg
    assert "x2" in msg
    assert "R$ 25,00" in msg


def test_payment_approved():
    msg = Telegram.payment_approved(order_id=7, amount=Decimal("99.90"))
    assert "Pagamento confirmado" in msg
    assert "#7" in msg
    assert "R$ 99,90" in msg


def test_payment_failed():
    msg = Telegram.payment_failed(
        order_id=7, amount=Decimal("99.90"), status="rejected"
    )
    assert "rejected" in msg
    assert "#7" in msg
