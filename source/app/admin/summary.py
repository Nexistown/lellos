from fastapi import Request

from source.boot.helpers import transform_to_float
from source.core.controller import Controller
from source.models.order import Order
from source.models.product import Product


class SummaryController(Controller):
    async def index(self, request: Request):
        today_summary = await Order().fetch_today_summary()

        month_summary = await Order().fetch_month_summary()

        active_products_count = await Product().find("active = 1").count()

        return {
            "today": {
                "orders": int(today_summary.orders_count or 0),
                "revenue": transform_to_float(today_summary.revenue),
                "pending": int(today_summary.pending or 0),
                "in_delivery": int(today_summary.in_delivery or 0),
                "delivered": int(today_summary.delivered or 0),
                "cancelled": int(today_summary.cancelled or 0),
            },
            "month": {
                "orders": int(month_summary.orders_count or 0),
                "revenue": transform_to_float(month_summary.revenue),
            },
            "products": {
                "active": int(active_products_count or 0),
            },
        }
