from fastapi import HTTPException, Request

from source.boot.helpers import serialize_product, has_sizes
from source.core.controller import Controller
from source.models.category import Category
from source.models.product import Product


class Products(Controller):
    async def index(self, request: Request, category: str | None = None):
        if category:
            cat = await Category().find("slug = :slug AND active = 1", slug=category).fetch()
            if cat is None:
                raise HTTPException(status_code=404, detail="category not found")
            rows = (
                await Product()
                .find("category_id = :cid AND active = 1", cid=cat.id)
                .order("id ASC")
                .fetch(all=True)
            )
            with_base_price = has_sizes(cat.slug)
        else:
            rows = await Product().find("active = 1").order("category_id ASC, id ASC").fetch(all=True)
            cats = await Category().fetch(all=True)
            base_price_by_cat = {c["id"]: has_sizes(c["slug"]) for c in cats}
            return [serialize_product(r, base_price_by_cat.get(r["category_id"], False)) for r in rows]

        return [serialize_product(r, with_base_price) for r in rows]
