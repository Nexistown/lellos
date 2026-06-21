from fastapi import Request

from source.core.controller import Controller
from source.models.neighborhood import Neighborhood


class NeighborhoodsPublic(Controller):
    async def index(self, request: Request):
        city = request.query_params.get("city", "")
        uf = request.query_params.get("uf", "")
        if city and uf:
            rows = await Neighborhood().find(
                "city = :c AND uf = :u", c=city, u=uf.upper()
            ).order("name ASC").fetch(all=True)
        else:
            rows = await Neighborhood().order("name ASC").fetch(all=True)
        return [r["name"] for r in rows]
