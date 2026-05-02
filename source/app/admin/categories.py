from fastapi import Request

from source.core.controller import Controller
from source.models.category import Category


class Categories(Controller):
    async def index(self, request: Request):
        rows = await Category().order("sort_order ASC, id ASC").fetch(all=True)
        return [
            {
                "id": r["id"],
                "slug": r["slug"],
                "label": r["label"],
                "icon": r["icon"],
                "sort_order": r["sort_order"],
                "active": bool(r["active"]),
            }
            for r in rows
        ]
