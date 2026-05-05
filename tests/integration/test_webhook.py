"""POST /webhook/mercadopago — mock MP API + idempotência."""
import pytest

from source.models.order import Order
from source.models.payment import Payment
from source.support.mercadopago import MercadoPago


pytestmark = pytest.mark.integration


class FakeMP:
    """Substitui chamadas HTTP reais para o MP."""

    def __init__(self, payload: dict) -> None:
        self._payload = payload
        self._callback = {}

    @classmethod
    def with_payload(cls, payload: dict):
        async def _create():
            return cls(payload)

        return _create

    async def get_payment(self, payment_id: str):
        self._callback = {**self._payload, "id": payment_id}
        return self

    def callback(self):
        return self._callback


@pytest.fixture
def patch_mp(monkeypatch):
    def _patch(payload: dict):
        async def fake_create():
            return FakeMP(payload)

        monkeypatch.setattr(MercadoPago, "create", staticmethod(fake_create))

    return _patch


async def _make_pending_order(customer_id_provider) -> int:
    from source.models.customer import Customer

    cust = Customer()
    cust.name = "Foo"
    cust.phone = "11987654321"
    saved_cust = await cust.save()

    order = Order()
    order.customer_id = saved_cust.id
    order.status = "aguardando"
    order.subtotal = "50.00"
    order.delivery_fee = "0.00"
    order.total = "50.00"
    saved = await order.save()
    return saved.id


async def test_webhook_approved_updates_order(client, seed_baseline, patch_mp):
    order_id = await _make_pending_order(None)
    patch_mp(
        {
            "status": "approved",
            "external_reference": str(order_id),
            "transaction_amount": 50.0,
            "date_approved": "2026-05-04T12:00:00Z",
        }
    )

    resp = await client.post(
        "/webhook/mercadopago",
        json={"type": "payment", "data": {"id": "PAY1"}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["payment_status"] == "approved"
    assert body["order_id"] == order_id

    order = await Order().find("id = :i", i=order_id).fetch()
    assert order.status == "pago"
    payments = await Payment().find("order_id = :o", o=order_id).fetch(all=True)
    assert len(payments) == 1


async def test_webhook_idempotent(client, seed_baseline, patch_mp):
    order_id = await _make_pending_order(None)
    patch_mp(
        {
            "status": "approved",
            "external_reference": str(order_id),
            "transaction_amount": 50.0,
            "date_approved": "2026-05-04T12:00:00Z",
        }
    )
    payload = {"type": "payment", "data": {"id": "PAY-DUP"}}
    r1 = await client.post("/webhook/mercadopago", json=payload)
    r2 = await client.post("/webhook/mercadopago", json=payload)
    assert r1.status_code == 200
    assert r2.status_code == 200
    payments = await Payment().find("order_id = :o", o=order_id).fetch(all=True)
    assert len(payments) == 1


async def test_webhook_no_payment_id_ignored(client, seed_baseline):
    resp = await client.post("/webhook/mercadopago", json={"type": "test"})
    assert resp.status_code == 200
    assert "ignored" in resp.json()


async def test_webhook_unknown_order_ignored(client, seed_baseline, patch_mp):
    patch_mp(
        {
            "status": "approved",
            "external_reference": "999999",
            "transaction_amount": 1.0,
            "date_approved": None,
        }
    )
    resp = await client.post(
        "/webhook/mercadopago",
        json={"type": "payment", "data": {"id": "PAY-X"}},
    )
    assert resp.status_code == 200
    assert "ignored" in resp.json()


async def test_webhook_signature_invalid(client, seed_baseline, patch_mp):
    """Quando mp_webhook_secret está configurado, assinatura inválida bloqueia."""
    from datalayer.connection import Connection

    driver = await Connection.driver()
    grammar = Connection.grammar()
    sql, params = grammar.translate(
        "UPDATE settings SET value = :v WHERE key_name = :k",
        {"k": "mp_webhook_secret", "v": "topsecret"},
    )
    await driver.execute(sql, params)

    patch_mp({"status": "approved", "external_reference": "1"})
    resp = await client.post(
        "/webhook/mercadopago",
        json={"type": "payment", "data": {"id": "PAY-BAD"}},
        headers={"x-signature": "ts=1,v1=deadbeef", "x-request-id": "r"},
    )
    assert resp.status_code == 401


async def test_webhook_query_data_id(client, seed_baseline, patch_mp):
    """Suporta data.id via query string além do body."""
    order_id = await _make_pending_order(None)
    patch_mp(
        {
            "status": "approved",
            "external_reference": str(order_id),
            "transaction_amount": 50.0,
        }
    )
    resp = await client.post("/webhook/mercadopago?data.id=ABC123", json={})
    assert resp.status_code == 200
    assert resp.json()["payment_status"] == "approved"
