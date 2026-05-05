from coffeecode_paginator import Paginator
from fastapi import HTTPException, Query, Request

from source.app.schemas.admin import AdminOrderUpdate
from source.core.controller import Controller
from source.models.customer import Customer
from source.models.order import Order
from source.models.order_item import OrderItem


async def _build_orders_filter(
    status: str | None, q: str | None, from_: str | None, to: str | None
) -> tuple[str, dict]:
    where = ["1=1"]
    params: dict = {}
    if status:
        where.append("status = :status")
        params["status"] = status
    if from_:
        where.append("created_at >= :from_dt")
        params["from_dt"] = from_
    if to:
        where.append("created_at < :to_dt")
        params["to_dt"] = to
    if q:
        like = f"%{q}%"
        customers = await (
            Customer().find("name LIKE :q OR phone LIKE :q", q=like).fetch(all=True)
        )
        ors = ["CAST(id AS CHAR) LIKE :q_like"]
        params["q_like"] = like
        if customers:
            ids_csv = ",".join(str(int(c.id)) for c in customers)
            ors.append(f"customer_id IN ({ids_csv})")
        where.append("(" + " OR ".join(ors) + ")")
    return " AND ".join(where), params


class Orders(Controller):
    async def index(
        self,
        request: Request,
        status: str | None = None,
        q: str | None = None,
        from_: str | None = Query(default=None, alias="from"),
        to: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ):
        page = max(1, page)
        page_size = max(1, min(page_size, 200))

        condition, params = await _build_orders_filter(status, q, from_, to)
        total = await Order().find(condition, **params).count()

        paginator = Paginator()
        paginator.pager(rows=total, limit=page_size, page=page)

        orders = await (
            Order()
            .find(condition, **params)
            .order("created_at DESC, id DESC")
            .limit(paginator.limit())
            .offset(paginator.offset())
            .fetch(all=True)
        )

        customer_ids = list({o.customer_id for o in orders})
        customers_by_id: dict = {}
        if customer_ids:
            customers = await Customer().in_("id", customer_ids).fetch(all=True)
            customers_by_id = {c.id: c for c in customers}

        order_ids = [o.id for o in orders]
        items_qty: dict = {}
        items_count: dict = {}
        if order_ids:
            order_items = await (
                OrderItem()
                .in_("order_id", order_ids)
                .columns("order_id, qty")
                .fetch(all=True)
            )
            for it in order_items:
                oid = it.order_id
                items_qty[oid] = items_qty.get(oid, 0) + int(it.qty or 0)
                items_count[oid] = items_count.get(oid, 0) + 1

        items = [
            {
                "id": o.id,
                "status": o.status,
                "subtotal": float(o.subtotal),
                "delivery_fee": float(o.delivery_fee),
                "total": float(o.total),
                "notes": o.notes,
                "init_point": o.mp_init_point,
                "created_at": o.created_at,
                "items_qty": items_qty.get(o.id, 0),
                "items_count": items_count.get(o.id, 0),
                "customer": {
                    "name": customers_by_id[o.customer_id].name
                    if o.customer_id in customers_by_id
                    else None,
                    "phone": customers_by_id[o.customer_id].phone
                    if o.customer_id in customers_by_id
                    else None,
                },
            }
            for o in orders
        ]
        return {
            "items": items,
            "page": paginator.page(),
            "page_size": page_size,
            "total": total,
            "total_pages": paginator.pages(),
        }

    async def show(self, request: Request, id: int):
        order = await Order().find_by_id(id)
        if order is None:
            raise HTTPException(status_code=404, detail="order not found")

        customer = await Customer().find_by_id(order.customer_id)
        items = await (
            OrderItem().find("order_id = :id", id=id).order("id ASC").fetch(all=True)
        )

        return {
            "id": order.id,
            "status": order.status,
            "subtotal": float(order.subtotal),
            "delivery_fee": float(order.delivery_fee),
            "total": float(order.total),
            "notes": order.notes,
            "init_point": order.mp_init_point,
            "preference_id": order.mp_preference_id,
            "created_at": order.created_at,
            "updated_at": order.updated_at,
            "customer": {
                "id": customer.id if customer else None,
                "name": customer.name if customer else None,
                "phone": customer.phone if customer else None,
            },
            "items": [
                {
                    "id": it.id,
                    "product_id": it.product_id,
                    "product_name": it.product_name,
                    "product_image_key": it.product_image_key,
                    "size_key": it.size_key,
                    "size_label": it.size_label,
                    "half_product_id": it.half_product_id,
                    "half_product_name": it.half_product_name,
                    "unit_price": float(it.unit_price),
                    "qty": int(it.qty),
                    "subtotal": float(it.subtotal),
                }
                for it in items
            ],
        }

    async def update(self, request: Request, id: int, payload: AdminOrderUpdate):
        order = await Order().find_by_id(id)
        if order is None:
            raise HTTPException(status_code=404, detail="order not found")
        if payload.status is not None:
            order.status = payload.status
        if payload.notes is not None:
            order.notes = payload.notes
        await order.save()
        return await self.show(request, id)
