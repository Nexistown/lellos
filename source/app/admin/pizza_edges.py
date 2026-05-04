from fastapi import HTTPException, Request

from source.app.schemas.admin import (
    PizzaEdgePatch,
    PizzaEdgeWrite,
    ProductEdgesReplace,
)
from source.core.controller import Controller
from source.models.pizza_edge import PizzaEdge
from source.models.pizza_size import PizzaSize
from source.models.product import Product
from source.models.product_size_edge import ProductSizeEdge


class PizzaEdges(Controller):
    @staticmethod
    def _serialize(row) -> dict:
        return {
            "id": row.id,
            "slug": row.slug,
            "name": row.name,
            "extra_price": float(row.extra_price),
            "sort_order": int(row.sort_order or 0),
            "active": bool(int(row.active or 0)),
        }

    async def index(self, request: Request, active: str = "all"):
        query = PizzaEdge()
        if active == "true":
            query = query.find("active = 1")
        elif active == "false":
            query = query.find("active = 0")
        rows = await query.order("sort_order ASC, id ASC").fetch(all=True)
        return [self._serialize(r) for r in rows]

    async def store(self, request: Request, payload: PizzaEdgeWrite):
        existing = await PizzaEdge().find("slug = :s", s=payload.slug).fetch()
        if existing is not None:
            raise HTTPException(status_code=400, detail="slug já existe")

        edge = PizzaEdge()
        edge.slug = payload.slug
        edge.name = payload.name
        edge.extra_price = str(payload.extra_price)
        edge.sort_order = payload.sort_order
        edge.active = 1 if payload.active else 0
        saved = await edge.save()
        return self._serialize(await PizzaEdge().find("id = :i", i=saved.id).fetch())

    async def update(self, request: Request, id: int, payload: PizzaEdgePatch):
        edge = await PizzaEdge().find("id = :i", i=id).fetch()
        if edge is None:
            raise HTTPException(status_code=404, detail="edge not found")

        data = payload.model_dump(exclude_unset=True)
        if "slug" in data and data["slug"] != edge.slug:
            clash = await PizzaEdge().find("slug = :s AND id <> :i", s=data["slug"], i=id).fetch()
            if clash is not None:
                raise HTTPException(status_code=400, detail="slug já existe")
            edge.slug = data["slug"]
        if "name" in data:
            edge.name = data["name"]
        if "extra_price" in data:
            edge.extra_price = str(data["extra_price"])
        if "sort_order" in data:
            edge.sort_order = data["sort_order"]
        if "active" in data:
            edge.active = 1 if data["active"] else 0

        await edge.save()
        return self._serialize(edge)

    async def destroy(self, request: Request, id: int):
        edge = await PizzaEdge().find("id = :i", i=id).fetch()
        if edge is None:
            raise HTTPException(status_code=404, detail="edge not found")
        await edge.destroy()
        return None


class ProductEdges(Controller):
    """Matriz de bordas permitidas por produto-pizza."""

    async def index(self, request: Request, id: int):
        product = await Product().find("id = :i", i=id).fetch()
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")

        rows = await (
            ProductSizeEdge()
            .find("product_id = :p", p=id)
            .fetch(all=True)
        )
        combos = [
            {"size_id": int(r.pizza_size_id), "edge_id": int(r.pizza_edge_id)}
            for r in rows
        ]
        return {"product_id": id, "combos": combos}

    async def replace(self, request: Request, id: int, payload: ProductEdgesReplace):
        product = await Product().find("id = :i", i=id).fetch()
        if product is None:
            raise HTTPException(status_code=404, detail="product not found")

        size_ids = {c.size_id for c in payload.combos}
        edge_ids = {c.edge_id for c in payload.combos}

        if size_ids:
            sizes = await PizzaSize().in_("id", list(size_ids)).fetch(all=True)
            if len(sizes) != len(size_ids):
                raise HTTPException(status_code=400, detail="size_id inválido")
        if edge_ids:
            edges = await PizzaEdge().in_("id", list(edge_ids)).fetch(all=True)
            if len(edges) != len(edge_ids):
                raise HTTPException(status_code=400, detail="edge_id inválido")

        existing = await (
            ProductSizeEdge().find("product_id = :p", p=id).fetch(all=True)
        )
        for row in existing:
            await row.destroy()

        for combo in payload.combos:
            pse = ProductSizeEdge()
            pse._timestamps = False
            pse.product_id = id
            pse.pizza_size_id = combo.size_id
            pse.pizza_edge_id = combo.edge_id
            await pse.save()

        return await self.index(request, id)
