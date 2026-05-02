from datalayer.connection import Connection
from fastapi import Request

from source.app.schemas.admin import BusinessHoursReplace
from source.core.controller import Controller
from source.models.business_hour import BusinessHour


def _serialize(row: dict) -> dict:
    def _hms(v):
        if v is None:
            return None
        return str(v)

    return {
        "id": row.get("id"),
        "weekday": int(row["weekday"]),
        "open": bool(row["open"]),
        "opens_at": _hms(row.get("opens_at")),
        "closes_at": _hms(row.get("closes_at")),
    }


class BusinessHours(Controller):
    async def index(self, request: Request):
        business_hours = await (BusinessHour().find()
                                .columns("id, weekday, `open`, opens_at, closes_at")
                                .order("weekday ASC")
                                .fetch(True))

        return [_serialize(r.data()) for r in business_hours]

    async def update(self, request: Request, payload: BusinessHoursReplace):
        business_hour = BusinessHour()
        for day in payload.days:
            business_hour.id = day.id
            business_hour.weekday = day.weekday
            business_hour.open = 1 if day.open else 0
            business_hour.opens_at = day.opens_at
            business_hour.closes_at = day.closes_at

            await business_hour.save()

        return await self.index(request)
