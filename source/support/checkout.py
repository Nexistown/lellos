from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException

from source.app.schemas.checkout import CheckoutAddress, CheckoutItem, CheckoutPayload
from source.models.category import Category
from source.models.customer import Customer
from source.models.delivery_zone import DeliveryZoneNeighborhood
from source.models.order import Order
from source.models.order_item import OrderItem
from source.models.pizza_edge import PizzaEdge
from source.models.pizza_size import PizzaSize
from source.models.product import Product
from source.models.product_size_edge import ProductSizeEdge
from source.models.setting import Setting
from source.support.store_status import StoreStatus


@dataclass
class PricedItem:
    product: dict
    half_product: dict | None
    size: dict | None
    edge: dict | None
    qty: int
    unit_price: Decimal
    subtotal: Decimal


@dataclass
class CheckoutResult:
    order_id: int
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    customer_id: int


class Checkout:
    def __init__(self, payload: CheckoutPayload) -> None:
        self._payload: CheckoutPayload = payload
        self.priced: list[PricedItem] = []
        self.result: CheckoutResult | None = None

    async def process(self) -> "Checkout":
        await self._ensure_store_open()
        self.priced = [await self._price_item(it) for it in self._payload.items]
        subtotal = self._money(sum((p.subtotal for p in self.priced), Decimal("0")))
        address = self._payload.address
        delivery_fee = await self._calc_delivery_fee(subtotal, address.neighborhood)
        total = self._money(subtotal + delivery_fee)

        customer_id = await self._upsert_customer(
            self._payload.customer.name, self._payload.customer.phone, address
        )
        order_id = await self._persist_order(customer_id, subtotal, delivery_fee, total, address)
        await self._persist_items(order_id)

        self.result = CheckoutResult(
            order_id=order_id,
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=total,
            customer_id=customer_id,
        )
        return self

    @staticmethod
    def _money(value: Decimal | float | int | str) -> Decimal:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def _category_has_sizes(slug: str) -> bool:
        return slug.startswith("pizzas")

    @staticmethod
    async def _ensure_store_open() -> None:
        status = await StoreStatus.current()
        if not status.open:
            raise HTTPException(
                status_code=409, detail=status.message or "Loja fechada no momento"
            )

    @staticmethod
    async def _calc_delivery_fee(subtotal: Decimal, neighborhood: str) -> Decimal:
        zone_row = await DeliveryZoneNeighborhood().find(
            "LOWER(name) = LOWER(:n)", n=neighborhood.strip()
        ).fetch()

        if zone_row is not None:
            from source.models.delivery_zone import DeliveryZone
            zone = await DeliveryZone().find("id = :id AND active = 1", id=zone_row.zone_id).fetch()
            if zone is not None:
                free_min = Checkout._money(str(zone.free_delivery_min or "0"))
                if free_min > 0 and subtotal >= free_min:
                    return Checkout._money("0")
                return Checkout._money(str(zone.fee))

        raw = await Setting().find_setting("delivery_fee", "0")
        try:
            fee = Checkout._money(raw or "0")
        except Exception:
            fee = Checkout._money("0")

        free_min_raw = await Setting().find_setting("free_delivery_min", "0")
        try:
            free_min = Checkout._money(free_min_raw or "0")
        except Exception:
            free_min = Checkout._money("0")

        if free_min > 0 and subtotal >= free_min:
            return Checkout._money("0")
        return fee

    @staticmethod
    async def _load_size(size_key: str) -> dict:
        row = await PizzaSize().find("size_key = :k", k=size_key.upper()).fetch()
        if row is None:
            raise HTTPException(status_code=400, detail=f"size '{size_key}' not found")
        return {
            "id": row.id,
            "size_key": row.size_key,
            "label": row.label,
            "multiplier": Decimal(str(row.multiplier)),
            "allow_half": bool(int(row.allow_half or 0)),
        }

    @staticmethod
    async def _load_edge(edge_id: int) -> dict:
        row = await PizzaEdge().find("id = :i AND active = 1", i=edge_id).fetch()
        if row is None:
            raise HTTPException(status_code=400, detail=f"edge {edge_id} not found or inactive")
        return {
            "id": row.id,
            "slug": row.slug,
            "name": row.name,
            "extra_price": Decimal(str(row.extra_price)),
        }

    @staticmethod
    async def _edge_allowed(*, product_id: int, size_id: int, edge_id: int) -> bool:
        row = await (
            ProductSizeEdge()
            .find(
                "product_id = :p AND pizza_size_id = :s AND pizza_edge_id = :e",
                p=product_id, s=size_id, e=edge_id,
            )
            .fetch()
        )
        return row is not None

    @staticmethod
    async def _load_product(product_id: int) -> dict:
        row = await Product().find("id = :id AND active = 1", id=product_id).fetch()
        if row is None:
            raise HTTPException(
                status_code=400, detail=f"product {product_id} not found or inactive"
            )
        return {
            "id": row.id,
            "category_id": row.category_id,
            "name": row.name,
            "image_key": row.image_key,
            "unit_price": Decimal(str(row.unit_price)) if row.unit_price is not None else None,
            "base_price": Decimal(str(row.base_price)) if row.base_price is not None else None,
        }

    @staticmethod
    async def _load_category(category_id: int) -> dict:
        row = await Category().find("id = :id", id=category_id).fetch()
        if row is None:
            raise HTTPException(status_code=400, detail="invalid category")
        return {"id": row.id, "slug": row.slug, "label": row.label}

    async def _price_item(self, item: CheckoutItem) -> PricedItem:
        product = await self._load_product(item.product_id)
        category = await self._load_category(product["category_id"])
        has_sizes = self._category_has_sizes(category["slug"])

        size = None
        half_product = None
        edge = None

        if has_sizes:
            if not item.size_key:
                raise HTTPException(
                    status_code=400, detail=f"size_key required for {category['slug']}"
                )
            if product["base_price"] is None:
                raise HTTPException(
                    status_code=400, detail=f"product {product['id']} missing base_price"
                )
            size = await self._load_size(item.size_key)

            base = product["base_price"]
            if item.half_product_id:
                if not size["allow_half"]:
                    raise HTTPException(
                        status_code=400,
                        detail=f"tamanho {size['size_key']} não permite meio-a-meio",
                    )
                half = await self._load_product(item.half_product_id)
                if half["category_id"] != product["category_id"]:
                    raise HTTPException(
                        status_code=400, detail="half_product must be in same category"
                    )
                if half["base_price"] is None:
                    raise HTTPException(
                        status_code=400, detail=f"half product {half['id']} missing base_price"
                    )
                half_product = half
                base = max(base, half["base_price"])
            unit_price = self._money(base * size["multiplier"])

            if item.edge_id:
                edge = await self._load_edge(item.edge_id)
                allowed = await self._edge_allowed(
                    product_id=product["id"], size_id=size["id"], edge_id=edge["id"]
                )
                if not allowed:
                    raise HTTPException(
                        status_code=400,
                        detail="borda não permitida para este sabor neste tamanho",
                    )
                if half_product:
                    half_allowed = await self._edge_allowed(
                        product_id=half_product["id"],
                        size_id=size["id"],
                        edge_id=edge["id"],
                    )
                    if not half_allowed:
                        raise HTTPException(
                            status_code=400,
                            detail="borda não permitida para o segundo sabor",
                        )
                unit_price = self._money(unit_price + edge["extra_price"])
        else:
            if item.size_key or item.half_product_id or item.edge_id:
                raise HTTPException(
                    status_code=400, detail="size/half/edge not allowed for this product"
                )
            if product["unit_price"] is None:
                raise HTTPException(
                    status_code=400, detail=f"product {product['id']} missing unit_price"
                )
            unit_price = self._money(product["unit_price"])

        subtotal = self._money(unit_price * item.qty)
        return PricedItem(
            product=product,
            half_product=half_product,
            size=size,
            edge=edge,
            qty=item.qty,
            unit_price=unit_price,
            subtotal=subtotal,
        )

    @staticmethod
    async def _upsert_customer(name: str, phone: str, address: CheckoutAddress) -> int:
        existing = await Customer().find("phone = :p", p=phone).fetch()
        if existing is not None:
            existing.name = name
            existing.cep = address.cep
            existing.street = address.street
            existing.number = address.number
            existing.complement = address.complement
            existing.neighborhood = address.neighborhood
            existing.city = address.city
            existing.state = address.state
            await existing.save()
            return existing.id
        customer = Customer()
        customer.name = name
        customer.phone = phone
        customer.cep = address.cep
        customer.street = address.street
        customer.number = address.number
        customer.complement = address.complement
        customer.neighborhood = address.neighborhood
        customer.city = address.city
        customer.state = address.state
        saved = await customer.save()
        return saved.id

    async def _persist_order(
        self,
        customer_id: int,
        subtotal: Decimal,
        delivery_fee: Decimal,
        total: Decimal,
        address: CheckoutAddress,
    ) -> int:
        order = Order()
        order.customer_id = customer_id
        order.status = "aguardando"
        order.subtotal = str(subtotal)
        order.delivery_fee = str(delivery_fee)
        order.total = str(total)
        order.cep = address.cep
        order.street = address.street
        order.number = address.number
        order.complement = address.complement
        order.neighborhood = address.neighborhood
        order.city = address.city
        order.state = address.state
        saved = await order.save()
        return saved.id

    async def _persist_items(self, order_id: int) -> None:
        for p in self.priced:
            oi = OrderItem()
            oi._timestamps = False
            oi.order_id = order_id
            oi.product_id = p.product["id"]
            oi.product_name = p.product["name"]
            oi.product_image_key = p.product["image_key"]
            if p.size:
                oi.size_key = p.size["size_key"]
                oi.size_label = p.size["label"]
            if p.half_product:
                oi.half_product_id = p.half_product["id"]
                oi.half_product_name = p.half_product["name"]
            if p.edge:
                oi.edge_id = p.edge["id"]
                oi.edge_name = p.edge["name"]
                oi.edge_extra_price = str(p.edge["extra_price"])
            oi.unit_price = str(p.unit_price)
            oi.qty = p.qty
            oi.subtotal = str(p.subtotal)
            await oi.save()
