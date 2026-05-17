from fastapi import Request

from source.core.controller import Controller
from source.models.delivery_zone import DeliveryZone, DeliveryZoneNeighborhood


class DeliveryZonesPublic(Controller):
    async def index(self, request: Request):
        rows = await DeliveryZone().find("active = 1").order("name ASC").fetch(all=True)
        result = []
        for r in rows:
            neighborhoods = await DeliveryZoneNeighborhood().find(
                "zone_id = :z", z=r["id"]
            ).fetch(all=True)
            result.append({
                "id": r["id"],
                "name": r["name"],
                "fee": float(r["fee"]),
                "free_delivery_min": float(r["free_delivery_min"] or 0),
                "neighborhoods": [n["name"] for n in neighborhoods],
            })
        return result
