from fastapi import Request

from source.core.controller import Controller
from source.models.category import Category
from source.models.order import Order
from source.models.order_item import OrderItem
from source.models.product import Product

_DAY_LABELS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


class Report(Controller):
    async def weekly(self, request: Request):
        weekly_orders = await Order().fetch_week_summary()

        revenue_by_day = {int(order.weekday_idx): float(order.revenue) for order in weekly_orders}
        orders_by_day = {int(order.weekday_idx): int(order.orders) for order in weekly_orders}
        max_rev = max(revenue_by_day.values(), default=0.0) or 1.0
        max_ord = max(orders_by_day.values(), default=0) or 1

        days = []
        for idx, label in enumerate(_DAY_LABELS):
            rev = revenue_by_day.get(idx, 0.0)
            ords = orders_by_day.get(idx, 0)
            days.append(
                {
                    "weekday": idx,
                    "label": label,
                    "revenue": rev,
                    "orders": ords,
                    "revenue_pct": round((rev / max_rev) * 100, 2),
                    "orders_pct": round((ords / max_ord) * 100, 2),
                }
            )
        return {"days": days}

    async def categories(self, request: Request):
        categories = await Category().order("sort_order ASC, id ASC").fetch(True)
        products = await Product().columns("id, category_id").fetch(True)

        valid_orders = await Order().find("status <> :s", s="cancelado").columns("id").fetch(True)
        valid_order_ids = [order["id"] for order in valid_orders]

        if valid_order_ids:
            items = (
                await OrderItem()
                .columns("product_id, qty, subtotal")
                .in_("order_id", valid_order_ids)
                .fetch(True)
            )
        else:
            items = []

        category_by_product = {product["id"]: product["category_id"] for product in products}

        agg = {category["id"]: {"revenue": 0.0, "qty": 0} for category in categories}
        for item in items:
            cat_id = category_by_product.get(item["product_id"])
            if cat_id is None or cat_id not in agg:
                continue
            agg[cat_id]["revenue"] += float(item["subtotal"] or 0)
            agg[cat_id]["qty"] += int(item["qty"] or 0)

        total = sum(v["revenue"] for v in agg.values()) or 1.0
        ordered = sorted(categories, key=lambda c: agg[c["id"]]["revenue"], reverse=True)
        return [
            {
                "category_id": c["id"],
                "slug": c["slug"],
                "label": c["label"],
                "revenue": agg[c["id"]]["revenue"],
                "qty": agg[c["id"]]["qty"],
                "pct": round((agg[c["id"]]["revenue"] / total) * 100, 2),
            }
            for c in ordered
        ]

    async def top(self, request: Request, limit: int = 10):
        limit = max(1, min(limit, 50))

        valid_orders = await Order().find("status <> :s", s="cancelado").columns("id").fetch(True)
        valid_order_ids = [order["id"] for order in valid_orders]

        if not valid_order_ids:
            return []

        items = (
            await OrderItem()
            .columns("product_id, product_name, qty, subtotal")
            .in_("order_id", valid_order_ids)
            .fetch(True)
        )

        agg: dict[tuple, dict] = {}
        for item in items:
            key = (item["product_id"], item["product_name"])
            bucket = agg.setdefault(key, {"qty": 0, "revenue": 0.0})
            bucket["qty"] += int(item["qty"] or 0)
            bucket["revenue"] += float(item["subtotal"] or 0)

        ordered = sorted(agg.items(), key=lambda kv: kv[1]["qty"], reverse=True)[:limit]
        return [
            {
                "product_id": product_id,
                "name": product_name,
                "qty": bucket["qty"],
                "revenue": bucket["revenue"],
            }
            for (product_id, product_name), bucket in ordered
        ]
