from datalayer.connection import Connection
from fastapi import HTTPException, Query, Request

from source.app.schemas.admin import AdminOrderUpdate
from source.core.controller import Controller
from source.models.order import Order


def _build_filters(
    status: str | None, q: str | None, from_: str | None, to: str | None
) -> tuple[str, dict]:
    where = ["1=1"]
    params: dict = {}
    if status:
        where.append("o.status = :status")
        params["status"] = status
    if q:
        where.append("(c.name LIKE :q OR c.phone LIKE :q OR CAST(o.id AS CHAR) LIKE :q)")
        params["q"] = f"%{q}%"
    if from_:
        where.append("o.created_at >= :from_dt")
        params["from_dt"] = from_
    if to:
        where.append("o.created_at < :to_dt")
        params["to_dt"] = to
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
        offset = (page - 1) * page_size

        driver = await Connection.driver()
        grammar = Connection.grammar()
        clause, params = _build_filters(status, q, from_, to)

        sql, p = grammar.translate(
            f"""
            SELECT COUNT(*) AS total
            FROM orders o
            JOIN customers c ON c.id = o.customer_id
            WHERE {clause}
            """,
            params,
        )
        total = int((await driver.fetch(sql, p))[0]["total"] or 0)

        list_params = dict(params, limit=page_size, offset=offset)
        sql, p = grammar.translate(
            f"""
            SELECT o.id, o.status, o.subtotal, o.delivery_fee, o.total,
                   o.notes, o.mp_init_point, o.created_at, o.updated_at,
                   c.name AS customer_name, c.phone AS customer_phone,
                   COALESCE((SELECT SUM(qty) FROM order_items WHERE order_id = o.id), 0) AS items_qty,
                   (SELECT COUNT(*) FROM order_items WHERE order_id = o.id) AS items_count
            FROM orders o
            JOIN customers c ON c.id = o.customer_id
            WHERE {clause}
            ORDER BY o.created_at DESC, o.id DESC
            LIMIT :limit OFFSET :offset
            """,
            list_params,
        )
        rows = await driver.fetch(sql, p)

        items = [
            {
                "id": r["id"],
                "status": r["status"],
                "subtotal": float(r["subtotal"]),
                "delivery_fee": float(r["delivery_fee"]),
                "total": float(r["total"]),
                "notes": r["notes"],
                "init_point": r["mp_init_point"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                "items_qty": int(r["items_qty"] or 0),
                "items_count": int(r["items_count"] or 0),
                "customer": {"name": r["customer_name"], "phone": r["customer_phone"]},
            }
            for r in rows
        ]
        return {"items": items, "page": page, "page_size": page_size, "total": total}

    async def show(self, request: Request, id: int):
        driver = await Connection.driver()
        grammar = Connection.grammar()
        sql, p = grammar.translate(
            """
            SELECT o.id, o.status, o.subtotal, o.delivery_fee, o.total,
                   o.notes, o.mp_init_point, o.mp_preference_id,
                   o.created_at, o.updated_at,
                   c.id AS customer_id, c.name AS customer_name, c.phone AS customer_phone
            FROM orders o
            JOIN customers c ON c.id = o.customer_id
            WHERE o.id = :id
            """,
            {"id": id},
        )
        row = await driver.fetch_one(sql, p)
        if row is None:
            raise HTTPException(status_code=404, detail="order not found")

        sql, p = grammar.translate(
            """
            SELECT id, product_id, product_name, product_image_key, size_key, size_label,
                   half_product_id, half_product_name, unit_price, qty, subtotal
            FROM order_items WHERE order_id = :id ORDER BY id ASC
            """,
            {"id": id},
        )
        items = await driver.fetch(sql, p)

        return {
            "id": row["id"],
            "status": row["status"],
            "subtotal": float(row["subtotal"]),
            "delivery_fee": float(row["delivery_fee"]),
            "total": float(row["total"]),
            "notes": row["notes"],
            "init_point": row["mp_init_point"],
            "preference_id": row["mp_preference_id"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
            "customer": {
                "id": row["customer_id"],
                "name": row["customer_name"],
                "phone": row["customer_phone"],
            },
            "items": [
                {
                    "id": it["id"],
                    "product_id": it["product_id"],
                    "product_name": it["product_name"],
                    "product_image_key": it["product_image_key"],
                    "size_key": it["size_key"],
                    "size_label": it["size_label"],
                    "half_product_id": it["half_product_id"],
                    "half_product_name": it["half_product_name"],
                    "unit_price": float(it["unit_price"]),
                    "qty": int(it["qty"]),
                    "subtotal": float(it["subtotal"]),
                }
                for it in items
            ],
        }

    async def update(self, request: Request, id: int, payload: AdminOrderUpdate):
        order = await Orders().find("id = :id", id=id).fetch()
        if order is None:
            raise HTTPException(status_code=404, detail="order not found")
        if payload.status is not None:
            order.status = payload.status
        if payload.notes is not None:
            order.notes = payload.notes
        await order.save()
        return await self.show(request, id)
