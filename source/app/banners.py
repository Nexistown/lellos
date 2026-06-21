from fastapi import Request

from source.core.controller import Controller
from source.models.banner import Banner


class BannersPublic(Controller):
    async def index(self, request: Request):
        rows = await Banner().find("active = 1").order("sort_order ASC, id ASC").fetch(all=True)
        return [
            {
                "id": int(r.id),
                "title": r.title,
                "image_url": r.image_url,
                "link_url": r.link_url,
            }
            for r in rows
            if r.image_url
        ]
