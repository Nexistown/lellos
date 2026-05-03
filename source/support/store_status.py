from __future__ import annotations

from datetime import datetime, time

from datalayer.connection import Connection

from source.models.business_hour import BusinessHour


class StoreStatus:
    def __init__(self, open: bool, message: str | None = None) -> None:
        self.open = open
        self.message = message

    @classmethod
    async def current(cls) -> "StoreStatus":
        tz = Connection.timezone()
        now = datetime.now(tz)
        weekday = now.weekday()
        current = now.time().replace(microsecond=0)

        row = await BusinessHour().find("weekday = :w", w=weekday).fetch()
        if row is None or not int(row.open or 0):
            return cls(False, "Loja fechada hoje")

        opens = cls._parse_time(row.opens_at)
        closes = cls._parse_time(row.closes_at)
        if opens is None or closes is None:
            return cls(False, "Horário não definido")

        if opens <= closes:
            ok = opens <= current < closes
        else:
            ok = current >= opens or current < closes

        if not ok:
            return cls(
                False,
                f"Aberto entre {cls._fmt_hm(row.opens_at)} e {cls._fmt_hm(row.closes_at)}",
            )
        return cls(True)

    def to_dict(self) -> dict:
        return {"open": self.open, "message": self.message}

    @staticmethod
    def _parse_time(value) -> time | None:
        if value is None:
            return None
        if isinstance(value, time):
            return value
        parts = str(value).split(":")
        try:
            h, m = int(parts[0]), int(parts[1])
            s = int(parts[2]) if len(parts) > 2 else 0
            return time(h, m, s)
        except (ValueError, IndexError):
            return None

    @staticmethod
    def _fmt_hm(value) -> str:
        return str(value)[:5] if value else ""
