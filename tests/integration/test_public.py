"""Endpoints públicos: /, /api/products."""
import pytest


pytestmark = pytest.mark.integration


async def test_index_renders(client, seed_baseline):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


async def test_products_empty(client, seed_baseline):
    resp = await client.get("/api/products")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_products_lists_active(client, make_product):
    await make_product(slug="bebidas", name="Coca", unit_price="10.00")
    await make_product(slug="bebidas", name="Inativa", unit_price="5.00", active=0)
    resp = await client.get("/api/products")
    assert resp.status_code == 200
    items = resp.json()
    names = [i["name"] for i in items]
    assert "Coca" in names
    assert "Inativa" not in names


async def test_products_filter_by_category(client, make_product):
    await make_product(slug="bebidas", name="Coca", unit_price="10.00")
    await make_product(slug="esfihas", name="Carne", unit_price="6.00")
    resp = await client.get("/api/products", params={"category": "esfihas"})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["name"] == "Carne"


async def test_products_invalid_category(client, seed_baseline):
    resp = await client.get("/api/products", params={"category": "fantasma"})
    assert resp.status_code == 404
