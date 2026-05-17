from fastapi import HTTPException, Request

from source.app.schemas.admin import DeliveryZonePatch, DeliveryZoneWrite
from source.core.controller import Controller
from source.models.delivery_zone import DeliveryZone, DeliveryZoneNeighborhood


class DeliveryZones(Controller):
    @staticmethod
    async def _neighborhoods(zone_id: int) -> list[str]:
        rows = await DeliveryZoneNeighborhood().find("zone_id = :z", z=zone_id).fetch(all=True)
        return [r["name"] for r in rows]

    @staticmethod
    async def _replace_neighborhoods(zone_id: int, names: list[str]) -> None:
        existing = await DeliveryZoneNeighborhood().find("zone_id = :z", z=zone_id).fetch(all=True)
        for row in existing:
            n = DeliveryZoneNeighborhood()
            n.id = row["id"]
            await n.destroy()
        for name in names:
            name = name.strip()
            if not name:
                continue
            n = DeliveryZoneNeighborhood()
            n._timestamps = False
            n.zone_id = zone_id
            n.name = name
            await n.save()

    def _serialize(self, row, neighborhoods: list[str]) -> dict:
        return {
            "id": row.id,
            "name": row.name,
            "fee": float(row.fee),
            "free_delivery_min": float(row.free_delivery_min or 0),
            "active": bool(int(row.active or 0)),
            "neighborhoods": neighborhoods,
        }

    async def index(self, request: Request):
        rows = await DeliveryZone().order("name ASC").fetch(all=True)
        result = []
        for r in rows:
            zone = DeliveryZone()
            zone.id = r["id"]
            zone.name = r["name"]
            zone.fee = r["fee"]
            zone.free_delivery_min = r["free_delivery_min"]
            zone.active = r["active"]
            neighborhoods = await self._neighborhoods(r["id"])
            result.append(self._serialize(zone, neighborhoods))
        return result

    async def store(self, request: Request, payload: DeliveryZoneWrite):
        zone = DeliveryZone()
        zone.name = payload.name
        zone.fee = str(payload.fee)
        zone.free_delivery_min = str(payload.free_delivery_min)
        zone.active = 1
        saved = await zone.save()
        await self._replace_neighborhoods(saved.id, payload.neighborhoods)
        neighborhoods = await self._neighborhoods(saved.id)
        return self._serialize(saved, neighborhoods)

    async def update(self, request: Request, id: int, payload: DeliveryZonePatch):
        zone = await DeliveryZone().find("id = :i", i=id).fetch()
        if zone is None:
            raise HTTPException(status_code=404, detail="zona não encontrada")
        data = payload.model_dump(exclude_unset=True)
        if "name" in data:
            zone.name = data["name"]
        if "fee" in data:
            zone.fee = str(data["fee"])
        if "free_delivery_min" in data:
            zone.free_delivery_min = str(data["free_delivery_min"])
        if "active" in data:
            zone.active = 1 if data["active"] else 0
        await zone.save()
        if "neighborhoods" in data and data["neighborhoods"] is not None:
            await self._replace_neighborhoods(id, data["neighborhoods"])
        neighborhoods = await self._neighborhoods(id)
        return self._serialize(zone, neighborhoods)

    async def destroy(self, request: Request, id: int):
        zone = await DeliveryZone().find("id = :i", i=id).fetch()
        if zone is None:
            raise HTTPException(status_code=404, detail="zona não encontrada")
        await zone.destroy()
        return None
