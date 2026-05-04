from fastapi import HTTPException, Request

from source.app.schemas.admin import PizzaSizePatch, PizzaSizeWrite
from source.core.controller import Controller
from source.models.pizza_size import PizzaSize


class PizzaSizes(Controller):
    @staticmethod
    def _serialize(row) -> dict:
        return {
            "id": row.id,
            "size_key": row.size_key,
            "label": row.label,
            "multiplier": float(row.multiplier),
            "allow_half": bool(int(row.allow_half or 0)),
            "sort_order": int(row.sort_order or 0),
        }

    async def index(self, request: Request):
        rows = await PizzaSize().order("sort_order ASC, id ASC").fetch(all=True)
        return [self._serialize(r) for r in rows]

    async def store(self, request: Request, payload: PizzaSizeWrite):
        size_key = payload.size_key.upper()
        existing = await PizzaSize().find("size_key = :k", k=size_key).fetch()
        if existing is not None:
            raise HTTPException(status_code=400, detail="size_key já existe")

        size = PizzaSize()
        size._timestamps = False
        size.size_key = size_key
        size.label = payload.label
        size.multiplier = str(payload.multiplier)
        size.allow_half = 1 if payload.allow_half else 0
        size.sort_order = payload.sort_order
        saved = await size.save()
        return self._serialize(await PizzaSize().find("id = :i", i=saved.id).fetch())

    async def update(self, request: Request, id: int, payload: PizzaSizePatch):
        size = await PizzaSize().find("id = :i", i=id).fetch()
        if size is None:
            raise HTTPException(status_code=404, detail="size not found")

        data = payload.model_dump(exclude_unset=True)
        if "size_key" in data:
            new_key = data["size_key"].upper()
            if new_key != size.size_key:
                clash = await PizzaSize().find("size_key = :k AND id <> :i", k=new_key, i=id).fetch()
                if clash is not None:
                    raise HTTPException(status_code=400, detail="size_key já existe")
            size.size_key = new_key
        if "label" in data:
            size.label = data["label"]
        if "multiplier" in data:
            size.multiplier = str(data["multiplier"])
        if "allow_half" in data:
            size.allow_half = 1 if data["allow_half"] else 0
        if "sort_order" in data:
            size.sort_order = data["sort_order"]

        size._timestamps = False
        await size.save()
        return self._serialize(size)

    async def destroy(self, request: Request, id: int):
        size = await PizzaSize().find("id = :i", i=id).fetch()
        if size is None:
            raise HTTPException(status_code=404, detail="size not found")
        await size.destroy()
        return None
