from fastapi import Request
from fastapi.responses import JSONResponse

from source.models.setting import Setting
from source.support.logger import Logger

_log = Logger.get(__name__)


class Health:
    @staticmethod
    async def check(request: Request):
        db_ok = False
        try:
            await Setting().find_setting("store_name", "")
            db_ok = True
        except Exception as e:
            _log.error(f"healthcheck: db error — {e}")

        status = "ok" if db_ok else "degraded"
        code = 200 if db_ok else 503
        return JSONResponse({"status": status, "db": "ok" if db_ok else "error"}, status_code=code)
