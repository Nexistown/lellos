from datalayer.connection import Connection
from fastapi import Request

from source.app.schemas.admin import BusinessHoursReplace
from source.core.controller import Controller


def _serialize(row: dict) -> dict:
    def _hms(v):
        if v is None:
            return None
        return str(v)

    return {
        "weekday": int(row["weekday"]),
        "open": bool(row["open"]),
        "opens_at": _hms(row.get("opens_at")),
        "closes_at": _hms(row.get("closes_at")),
    }


class BusinessHour(Controller):
    async def index(self, request: Request):
        driver = await Connection.driver()
        grammar = Connection.grammar()
        sql, p = grammar.translate(
            "SELECT weekday, `open`, opens_at, closes_at FROM business_hours ORDER BY weekday ASC",
            {},
        )
        rows = await driver.fetch(sql, p)
        return [_serialize(r) for r in rows]

    async def update(self, request: Request, payload: BusinessHoursReplace):
        driver = await Connection.driver()
        grammar = Connection.grammar()
        for d in payload.days:
            sql, p = grammar.translate(
                "INSERT INTO business_hours (weekday, `open`, opens_at, closes_at) "
                "VALUES (:wd, :op, :oa, :ca) "
                "ON DUPLICATE KEY UPDATE `open`=VALUES(`open`), opens_at=VALUES(opens_at), closes_at=VALUES(closes_at)",
                {
                    "wd": d.weekday,
                    "op": 1 if d.open else 0,
                    "oa": d.opens_at,
                    "ca": d.closes_at,
                },
            )
            await driver.execute(sql, p)
        return await self.index(request)
