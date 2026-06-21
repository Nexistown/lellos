import os
import time

from starlette.templating import Jinja2Templates

from source.boot.config import CONF_VIEW_PATH

_APP_VERSION = os.getenv("APP_VERSION", "")
_STATIC_VER = _APP_VERSION if _APP_VERSION else str(int(time.time()))


class View:
    def __init__(self, path: str = CONF_VIEW_PATH) -> None:
        self._engine = Jinja2Templates(directory=path)
        self._engine.env.globals["static_ver"] = _STATIC_VER

    def render(self, request, template_name: str, data: dict = None):
        return self._engine.TemplateResponse(request, template_name, data)
