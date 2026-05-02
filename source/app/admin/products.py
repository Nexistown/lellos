import os

from coffeecode_uploader.exceptions import UploaderException
from coffeecode_uploader.image import Image as ImageUploader
from coffeecode_uploader.uploaded_file import UploadedFile
from datalayer.connection import Connection
from fastapi import File, HTTPException, Request, UploadFile

from source.app.schemas.admin import AdminProductPatch, AdminProductWrite
from source.core.controller import Controller
from source.models.category import Category
from source.models.product import Product

UPLOAD_ROOT = "shared/assets/images"
UPLOAD_TYPE_DIR = "products"
MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/gif"}


def _serialize(row: dict) -> dict:
    return {
        "id": row["id"],
        "category_id": row["category_id"],
        "name": row["name"],
        "description": row.get("description"),
        "image_key": row.get("image_key"),
        "image_url": row.get("image_url"),
        "unit_price": float(row["unit_price"]) if row.get("unit_price") is not None else None,
        "base_price": float(row["base_price"]) if row.get("base_price") is not None else None,
        "popular": bool(row.get("popular")),
        "active": bool(row.get("active")),
    }


async def _row_by_id(id: int) -> dict:
    driver = await Connection.driver()
    grammar = Connection.grammar()
    sql, p = grammar.translate(
        """
        SELECT id, category_id, name, description, image_key, image_url,
               unit_price, base_price, popular, active
        FROM products WHERE id = :id
        """,
        {"id": id},
    )
    row = await driver.fetch_one(sql, p)
    if row is None:
        raise HTTPException(status_code=404, detail="product not found")
    return row


class Products(Controller):
    async def index(
        self,
        request: Request,
        category: str | None = None,
        q: str | None = None,
        active: str = "all",
    ):
        driver = await Connection.driver()
        grammar = Connection.grammar()
        where = ["1=1"]
        params: dict = {}
        if category:
            where.append("c.slug = :slug")
            params["slug"] = category
        if q:
            where.append("p.name LIKE :q")
            params["q"] = f"%{q}%"
        if active == "true":
            where.append("p.active = 1")
        elif active == "false":
            where.append("p.active = 0")

        sql, p = grammar.translate(
            f"""
            SELECT p.id, p.category_id, p.name, p.description, p.image_key, p.image_url,
                   p.unit_price, p.base_price, p.popular, p.active,
                   c.slug AS category_slug, c.label AS category_label
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE {' AND '.join(where)}
            ORDER BY p.id ASC
            """,
            params,
        )
        rows = await driver.fetch(sql, p)
        return [
            {**_serialize(r), "category_slug": r["category_slug"], "category_label": r["category_label"]}
            for r in rows
        ]

    async def store(self, request: Request, payload: AdminProductWrite):
        cat = await Category().find("id = :id", id=payload.category_id).fetch()
        if cat is None:
            raise HTTPException(status_code=400, detail="category not found")
        product = Products()
        product.category_id = payload.category_id
        product.name = payload.name
        product.description = payload.description
        product.image_key = payload.image_key
        product.unit_price = str(payload.unit_price) if payload.unit_price is not None else None
        product.base_price = str(payload.base_price) if payload.base_price is not None else None
        product.popular = 1 if payload.popular else 0
        product.active = 1 if payload.active else 0
        saved = await product.save()
        return _serialize(await _row_by_id(saved.id))

    async def update(self, request: Request, id: int, payload: AdminProductPatch):
        product = await Products().find("id = :id", id=id).fetch()
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")

        data = payload.model_dump(exclude_unset=True)

        if "category_id" in data:
            cat = await Category().find("id = :id", id=data["category_id"]).fetch()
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
        return _serialize(await _row_by_id(id))

    async def destroy(self, request: Request, id: int):
        product = await Products().find("id = :id", id=id).fetch()
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")
        product.active = 0
        await product.save()
        return None

    async def image(self, request: Request, id: int, file: UploadFile = File(...)):
        await _row_by_id(id)

        if file.content_type not in ALLOWED_MIME:
            raise HTTPException(status_code=415, detail=f"mime '{file.content_type}' não permitido")

        contents = await file.read()
        if len(contents) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="imagem maior que 5MB")
        if not contents:
            raise HTTPException(status_code=400, detail="arquivo vazio")

        os.makedirs(f"{UPLOAD_ROOT}/{UPLOAD_TYPE_DIR}", exist_ok=True)
        await file.seek(0)
        uploaded = UploadedFile.from_fastapi(file)

        try:
            uploader = ImageUploader(UPLOAD_ROOT, UPLOAD_TYPE_DIR, month_year_path=False)
            dst_path = uploader.upload(uploaded, name=f"product-{id}", width=1600)
        except UploaderException as e:
            raise HTTPException(status_code=400, detail=str(e))

        rel = dst_path.replace("\\", "/").lstrip("./")
        url = "/" + rel

        product = await Products().find("id = :id", id=id).fetch()
        product.image_url = url
        await product.save()
        return {"id": id, "image_url": url}
