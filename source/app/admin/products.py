from coffeecode_paginator import Paginator
from fastapi import File, HTTPException, Request, UploadFile

from source.app.schemas.admin import AdminProductPatch, AdminProductWrite
from source.core.controller import Controller
from source.models.category import Category
from source.models.product import Product
from source.support.upload import Upload

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/gif"}


class ProductsAdmin(Controller):
    @staticmethod
    def _serialize(product: Product) -> dict:
        return {
            "id": product.id,
            "category_id": product.category_id,
            "name": product.name,
            "description": product.description,
            "image_key": product.image_key,
            "image_url": product.image_url,
            "unit_price": float(product.unit_price) if product.unit_price is not None else None,
            "base_price": float(product.base_price) if product.base_price is not None else None,
            "popular": bool(product.popular),
            "active": bool(product.active),
        }

    async def index(
            self,
            request: Request,
            category: str | None = None,
            q: str | None = None,
            active: str = "all",
            page: int = 1,
            page_size: int = 20,
    ):
        page = max(1, page)
        page_size = max(1, min(page_size, 200))

        categories = await Category().fetch(all=True)
        category_index = {c["id"]: {"slug": c["slug"], "label": c["label"]} for c in categories}

        category_id_filter: int | None = None
        if category:
            match = next((c for c in categories if c["slug"] == category), None)
            if match is None:
                return {"items": [], "page": 1, "page_size": page_size, "total": 0, "total_pages": 0}
            category_id_filter = match["id"]

        clauses: list[str] = []
        params: dict = {}
        if category_id_filter is not None:
            clauses.append("category_id = :cid")
            params["cid"] = category_id_filter
        if q:
            clauses.append("name LIKE :q")
            params["q"] = f"%{q}%"
        if active == "true":
            clauses.append("active = 1")
        elif active == "false":
            clauses.append("active = 0")

        condition = " AND ".join(clauses) if clauses else None
        count_query = Product()
        if condition:
            count_query = count_query.find(condition, **params)
        total = await count_query.count()

        paginator = Paginator()
        paginator.pager(rows=total, limit=page_size, page=page)

        list_query = Product()
        if condition:
            list_query = list_query.find(condition, **params)
        products = await (
            list_query
            .order("id ASC")
            .limit(paginator.limit())
            .offset(paginator.offset())
            .fetch(all=True)
        )

        items = []
        for product in products:
            cat = category_index.get(product.category_id, {})
            items.append({
                **self._serialize(product),
                "category_slug": cat.get("slug"),
                "category_label": cat.get("label"),
            })
        return {
            "items": items,
            "page": paginator.page(),
            "page_size": page_size,
            "total": total,
            "total_pages": paginator.pages(),
        }

    async def store(self, request: Request, payload: AdminProductWrite):
        category = await Category().find_by_id(payload.category_id)
        if category is None:
            raise HTTPException(status_code=400, detail="category not found")

        product = Product()
        product.category_id = payload.category_id
        product.name = payload.name
        product.description = payload.description
        product.image_key = payload.image_key
        product.unit_price = str(payload.unit_price) if payload.unit_price is not None else None
        product.base_price = str(payload.base_price) if payload.base_price is not None else None
        product.popular = 1 if payload.popular else 0
        product.active = 1 if payload.active else 0
        saved = await product.save()
        return self._serialize(await Product().find_by_id(saved.id))

    async def update(self, request: Request, id: int, payload: AdminProductPatch):
        product = await Product().find_by_id(id)
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")

        data = payload.model_dump(exclude_unset=True)

        if "category_id" in data:
            cat = await Category().find_by_id(data["category_id"])
            if cat is None:
                raise HTTPException(status_code=400, detail="category not found")
            product.category_id = data["category_id"]
        for k in ("name", "description", "image_key"):
            if k in data:
                setattr(product, k, data[k])
        if "unit_price" in data:
            product.unit_price = str(data["unit_price"]) if data["unit_price"] is not None else None
        if "base_price" in data:
            product.base_price = str(data["base_price"]) if data["base_price"] is not None else None
        if "popular" in data:
            product.popular = 1 if data["popular"] else 0
        if "active" in data:
            product.active = 1 if data["active"] else 0

        # Validate XOR after merge
        has_unit = product.unit_price is not None
        has_base = product.base_price is not None
        if has_unit == has_base:
            raise HTTPException(status_code=400, detail="produto exige exatamente um entre unit_price e base_price")

        await product.save()
        return self._serialize(product)

    async def destroy(self, request: Request, id: int):
        product = await Product().find_by_id(id)
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")
        product.active = 0
        await product.save()
        return None

    async def image(self, request: Request, id: int, file: UploadFile = File(...)):
        product = await Product().find_by_id(id)
        if not product:
            raise HTTPException(status_code=404, detail="product not found")

        contents = await file.read()
        if len(contents) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="imagem maior que 5MB")
        if not contents:
            raise HTTPException(status_code=400, detail="arquivo vazio")

        upload = Upload()
        rel = upload.image(file, f"product-{id}", month_year_path=False)
        if not rel:
            raise HTTPException(status_code=400, detail=upload.message().text())
        url = "/" + rel

        product.image_url = url
        await product.save()
        return {"id": id, "image_url": url}
