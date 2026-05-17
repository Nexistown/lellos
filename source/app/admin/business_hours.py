from fastapi import Request

from source.app.schemas.admin import BusinessHoursReplace
from source.core.controller import Controller
from source.models.business_hour import BusinessHour


class BusinessHours(Controller):
    async def index(self, request: Request):
        business_hours = await (
            BusinessHour()
            .find()
            .columns("id, weekday, `open`, opens_at, closes_at")
            .order("weekday ASC")
            .fetch(True)
        )
        return [self._serialize(r.data()) for r in business_hours]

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

    @staticmethod
    def _fmt_time(val) -> str | None:
        if val is None:
            return None
        parts = str(val).split(":")
        if len(parts) < 2:
            return None
        return f"{int(parts[0]):02d}:{parts[1]}"

    @staticmethod
    def _serialize(row: dict) -> dict:
        return {
            "id": row.get("id"),
            "weekday": int(row["weekday"]),
            "open": bool(row["open"]),
            "opens_at": BusinessHours._fmt_time(row.get("opens_at")),
            "closes_at": BusinessHours._fmt_time(row.get("closes_at")),
        }
