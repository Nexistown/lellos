"""POST /checkout — validação, persistência, edge cases."""
import pytest

from source.models.order import Order
from source.models.order_item import OrderItem


pytestmark = pytest.mark.integration

DEFAULT_ADDRESS = {
    "cep": "64000000",
    "street": "Rua Teste",
    "number": "1",
    "neighborhood": "Centro",
    "city": "Teresina",
    "state": "PI",
}


async def test_checkout_simple_unit_product(client, make_product):
    p = await make_product(slug="bebidas", name="Coca", unit_price="10.00")
    payload = {
        "customer": {"name": "Foo", "phone": "11987654321"},
        "address": DEFAULT_ADDRESS,
        "items": [{"product_id": p.id, "qty": 2}],
    }
    resp = await client.post("/checkout", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["subtotal"] == 20.0
    assert body["total"] == 20.0
    assert body["order_id"] > 0

    order = await Order().find("id = :i", i=body["order_id"]).fetch()
    assert order.status == "aguardando"
    items = await OrderItem().find("order_id = :o", o=body["order_id"]).fetch(all=True)
    assert len(items) == 1
    assert items[0].qty == 2


async def test_checkout_pizza_size_pricing(client, make_product):
    p = await make_product(slug="pizzas", name="Calabresa", unit_price=None, base_price="50.00")
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [{"product_id": p.id, "qty": 1, "size_key": "G"}],
        },
    )
    assert resp.status_code == 201
    # base 50 × multiplier 1.80 = 90.00
    assert resp.json()["subtotal"] == 90.0


async def test_checkout_meio_a_meio_uses_max_base(client, make_product):
    a = await make_product(slug="pizzas", name="A", unit_price=None, base_price="40.00")
    b = await make_product(slug="pizzas", name="B", unit_price=None, base_price="60.00")
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [
                {
                    "product_id": a.id,
                    "qty": 1,
                    "size_key": "P",
                    "half_product_id": b.id,
                }
            ],
        },
    )
    assert resp.status_code == 201
    # max(40,60)=60 × 1.00 = 60.00
    assert resp.json()["subtotal"] == 60.0


async def test_checkout_pizza_without_size_rejected(client, make_product):
    p = await make_product(slug="pizzas", name="Calabresa", unit_price=None, base_price="50.00")
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [{"product_id": p.id, "qty": 1}],
        },
    )
    assert resp.status_code == 400


async def test_checkout_invalid_product(client, seed_baseline):
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [{"product_id": 9999, "qty": 1}],
        },
    )
    assert resp.status_code == 400


async def test_checkout_invalid_payload_422(client, seed_baseline):
    resp = await client.post(
        "/checkout",
        json={"customer": {"name": "x", "phone": "1"}, "items": []},
    )
    assert resp.status_code == 422


async def test_checkout_size_on_unit_product_rejected(client, make_product):
    p = await make_product(slug="bebidas", name="Coca", unit_price="10.00")
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [{"product_id": p.id, "qty": 1, "size_key": "P"}],
        },
    )
    assert resp.status_code == 400


async def test_checkout_store_closed(client, make_product, seed_baseline):
    """Fecha todos os dias e tenta comprar."""
    from source.models.business_hour import BusinessHour

    rows = await BusinessHour().fetch(all=True)
    for r in rows:
        r.open = 0
        await r.save()

    p = await make_product(slug="bebidas", name="Coca", unit_price="10.00")
    resp = await client.post(
        "/checkout",
        json={
            "customer": {"name": "Foo", "phone": "11987654321"},
            "address": DEFAULT_ADDRESS,
            "items": [{"product_id": p.id, "qty": 1}],
        },
    )
    assert resp.status_code == 409
