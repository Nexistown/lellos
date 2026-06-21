import json
import logging

from fastapi import HTTPException, Request

from source.app.schemas.checkout import CheckoutPayload
from source.boot.config import IMAGE_PALETTES
from source.boot.helpers import (
    has_sizes,
    mask_phone,
    serialize_product,
    serialize_size,
    transform_to_float,
)
from source.core.controller import Controller
from source.models.banner import Banner
from source.models.category import Category
from source.models.customer import Customer
from source.models.order import Order
from source.models.pizza_edge import PizzaEdge
from source.models.pizza_size import PizzaSize
from source.models.product import Product
from source.models.product_size_edge import ProductSizeEdge
from source.models.setting import Setting
from source.support.checkout import Checkout
from source.support.mercadopago import MercadoPago, MercadoPagoError
from source.support.store_status import StoreStatus
from source.support.telegram import Telegram, TelegramError

LOG = logging.getLogger(__name__)


class Web(Controller):
    async def index(self, request: Request):
        categories = await Category().find("active = 1").order("sort_order ASC, id ASC").fetch(all=True)
        sizes = await PizzaSize().order("sort_order ASC, id ASC").fetch(all=True)
        products = await Product().find("active = 1").order("category_id ASC, id ASC").fetch(all=True)

        products_by_category: dict[int, list[dict]] = {}
        for product in products:
            products_by_category.setdefault(product.category_id, []).append(product)

        serialized_sizes = [serialize_size(size) for size in sizes]

        menu: dict[str, dict] = {}
        for category in categories:
            slug = category.slug
            with_base_price = has_sizes(slug)
            bucket = {
                "label": category.label,
                "icon": category.icon,
                "items": [
                    serialize_product(product.data(), with_base_price)
                    for product in products_by_category.get(category.id, [])
                ],
            }
            if with_base_price:
                bucket["sizes"] = serialized_sizes
            menu[slug] = bucket

        edges = await PizzaEdge().find("active = 1").order("sort_order ASC, id ASC").fetch(all=True)
        edges_serialized = [
            {
                "id": int(e.id),
                "slug": e.slug,
                "name": e.name,
                "extra_price": transform_to_float(e.extra_price),
            }
            for e in edges
        ]
        pse_rows = await ProductSizeEdge().fetch(all=True)
        edges_by_product: dict[str, dict[int, list[int]]] = {}
        for row in pse_rows:
            pid = str(int(row.product_id))
            sid = int(row.pizza_size_id)
            eid = int(row.pizza_edge_id)
            edges_by_product.setdefault(pid, {}).setdefault(sid, []).append(eid)

        menu = {
            "categories": menu,
            "image_palettes": IMAGE_PALETTES,
            "edges": edges_serialized,
            "edges_by_product": edges_by_product,
        }

        store_status = await StoreStatus.current()

        from source.models.delivery_zone import DeliveryZone

        delivery_fee = transform_to_float(await Setting().find_setting("delivery_fee", "0"))
        free_delivery_min = transform_to_float(
            await Setting().find_setting("free_delivery_min", "0")
        )
        has_zones = await DeliveryZone().find("active = 1").fetch() is not None

        if delivery_fee <= 0:
            delivery_banner = "Entrega grátis"
        else:
            fee_str = f"R$ {delivery_fee:.2f}".replace(".", ",")
            fee_label = f"A partir de {fee_str}" if has_zones else f"Taxa de entrega: {fee_str}"
            if free_delivery_min > 0:
                min_str = f"R$ {free_delivery_min:.2f}".replace(".", ",")
                delivery_banner = f"{fee_label} · Grátis acima de {min_str}"
                if has_zones:
                    delivery_banner += " · varia por bairro"
            else:
                delivery_banner = fee_label
                if has_zones:
                    delivery_banner += " · varia por bairro"

        banner_rows = await Banner().find("active = 1").order("sort_order ASC, id ASC").fetch(all=True)
        banners_json = json.dumps(
            [
                {"id": int(b.id), "title": b.title, "image_url": b.image_url, "link_url": b.link_url}
                for b in banner_rows
                if b.image_url
            ],
            ensure_ascii=False,
        )

        return self._view.render(
            request,
            "web/catalog.html",
            {
                "menu_json": json.dumps(menu, ensure_ascii=False),
                "store_open": store_status.open,
                "store_message": store_status.message,
                "store_status_json": json.dumps(store_status.to_dict(), ensure_ascii=False),
                "delivery_banner": delivery_banner,
                "store_config_json": json.dumps(
                    {
                        "delivery_fee": delivery_fee,
                        "free_delivery_min": free_delivery_min,
                    },
                    ensure_ascii=False,
                ),
                "banners_json": banners_json,
            },
        )

    async def confirm(self, request: Request, order_id: int):
        order = await Order().find("id = :id", id=order_id).fetch()
        if order is None:
            raise HTTPException(status_code=404, detail="order not found")
        customer = await Customer().find("id = :id", id=order.customer_id).fetch()
        whatsapp = await Setting().find_setting("whatsapp", "")
        ctx = {
            "order": {
                "id": order.id,
                "status": order.status,
                "total": float(order.total),
                "init_point": order.mp_init_point,
            },
            "customer": {
                "name": customer.name if customer else "",
                "phone_masked": mask_phone(customer.phone if customer else ""),
            },
            "whatsapp": whatsapp,
        }
        return self._view.render(request, "web/confirm-purchase.html", ctx)

    @staticmethod
    async def _notify_admin_new_order(payload, result, priced) -> None:
        try:
            items = []
            for p in priced:
                name = p.product["name"]
                if p.half_product:
                    name = f"{name} / {p.half_product['name']}"
                if p.size:
                    name = f"{name} ({p.size['label']})"
                if p.edge:
                    name = f"{name} · borda {p.edge['name']}"
                items.append({"name": name, "qty": p.qty, "subtotal": p.subtotal})

            text = Telegram.order_created(
                order_id=result.order_id,
                customer_name=payload.customer.name,
                customer_phone=payload.customer.phone,
                items=items,
                subtotal=result.subtotal,
                delivery_fee=result.delivery_fee,
                total=result.total,
            )
            tg = await Telegram.create()
            await tg.send_message(text)
        except TelegramError as e:
            LOG.warning("telegram nao enviado (config): %s", e)
        except Exception as e:
            LOG.exception("telegram falhou inesperadamente: %s", e)

    async def checkout(self, request: Request, payload: CheckoutPayload):
        checkout = await Checkout(payload).process()
        result = checkout.result
        priced = checkout.priced

        await self._notify_admin_new_order(payload, result, priced)

        success_url = f"{str(request.base_url).rstrip('/')}/pedido/confirmado?order_id={result.order_id}"
        mp_data = {"preference_id": "", "init_point": ""}
        try:
            mp = await (await MercadoPago.create()).create_preference(
                order_id=result.order_id,
                priced=priced,
                delivery_fee=result.delivery_fee,
                payer_name=payload.customer.name,
                payer_phone=payload.customer.phone,
                success_url=success_url,
            )
            mp_data = mp.preference_result()
        except MercadoPagoError as e:
            LOG.warning("checkout sem MP: %s", e)

        if mp_data["preference_id"] or mp_data["init_point"]:
            order = await Order().find("id = :id", id=result.order_id).fetch()
            if order is not None:
                order.mp_preference_id = mp_data["preference_id"] or None
                order.mp_init_point = mp_data["init_point"] or None
                await order.save()

        return {
            "order_id": result.order_id,
            "preference_id": mp_data["preference_id"],
            "init_point": mp_data["init_point"],
            "subtotal": float(result.subtotal),
            "delivery_fee": float(result.delivery_fee),
            "total": float(result.total),
        }
