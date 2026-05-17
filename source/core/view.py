import os

from starlette.templating import Jinja2Templates

from source.boot.config import CONF_VIEW_PATH

_STATIC_VER = os.getenv("APP_VERSION", "dev")


class View:
    def __init__(self, path: str = CONF_VIEW_PATH) -> None:
        self._engine = Jinja2Templates(directory=path)
        self._engine.env.globals["static_ver"] = _STATIC_VER

    def render(self, request, template_name: str, data: dict = None):
        return self._engine.TemplateResponse(request, template_name, data)
