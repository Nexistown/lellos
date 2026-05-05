"""Admin CRUD de produtos — listagem, criar, editar, soft delete."""
import re

import pytest

from source.models.product import Product


pytestmark = pytest.mark.integration


CSRF_RE = re.compile(r'name="csrf_token"\s+value="([^"]+)"')


@pytest.fixture
async def authed_client(client, admin_user):
    """Cliente autenticado + CSRF token disponível."""
    show = await client.get("/admin/login")
    csrf = CSRF_RE.search(show.text).group(1)
    resp = await client.post(
        "/admin/login",
        data={
            "email": admin_user["email"],
            "password": admin_user["password"],
            "csrf_token": csrf,
        },
    )
    assert resp.status_code == 303
    return client, csrf


async def test_list_empty(authed_client, seed_baseline):
    client, _ = authed_client
    resp = await client.get("/admin/api/products")
    assert resp.status_code == 200
    body = resp.json()
    assert body["items"] == []
    assert body["total"] == 0


async def test_create_product(authed_client, seed_baseline):
    client, csrf = authed_client
    cid = seed_baseline["categories"]["bebidas"]
    resp = await client.post(
        "/admin/api/products",
        json={
            "category_id": cid,
            "name": "Coca",
            "unit_price": "10.00",
            "popular": False,
            "active": True,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Coca"
    assert body["unit_price"] == 10.0
    assert body["base_price"] is None


async def test_create_xor_violation(authed_client, seed_baseline):
    client, csrf = authed_client
    cid = seed_baseline["categories"]["bebidas"]
    resp = await client.post(
        "/admin/api/products",
        json={
            "category_id": cid,
            "name": "X",
            "unit_price": "1.00",
            "base_price": "2.00",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 422


async def test_update_product(authed_client, make_product):
    client, csrf = authed_client
    p = await make_product(name="Coca", unit_price="10.00")
    resp = await client.patch(
        f"/admin/api/products/{p.id}",
        json={"name": "Coca 2L", "unit_price": "12.50"},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Coca 2L"
    assert resp.json()["unit_price"] == 12.5


async def test_update_not_found(authed_client, seed_baseline):
    client, csrf = authed_client
    resp = await client.patch(
        "/admin/api/products/99999",
        json={"name": "ghost"},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 404


async def test_destroy_soft_delete(authed_client, make_product):
    client, csrf = authed_client
    p = await make_product(name="Para apagar", unit_price="5.00")
    resp = await client.delete(
        f"/admin/api/products/{p.id}",
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 204

    row = await Product().find("id = :i", i=p.id).fetch()
    assert row is not None
    assert int(row.active) == 0


async def test_csrf_required_for_writes(authed_client, seed_baseline):
    client, _ = authed_client
    cid = seed_baseline["categories"]["bebidas"]
    resp = await client.post(
        "/admin/api/products",
        json={"category_id": cid, "name": "Sem CSRF", "unit_price": "1.00"},
    )
    assert resp.status_code == 403


async def test_filter_by_search(authed_client, make_product):
    client, _ = authed_client
    await make_product(name="Coca 2L", unit_price="10.00")
    await make_product(name="Pepsi 2L", unit_price="9.00")
    resp = await client.get("/admin/api/products", params={"q": "Coca"})
    assert resp.status_code == 200
    body = resp.json()
    items = body["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Coca 2L"
