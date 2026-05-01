class Message:
    def __init__(self) -> None:
        self._title = ""
        self._before = ""
        self._after = ""
        self._type = "info"
        self._icon = "ph ph-info"

    def text(self) -> str:
        return f"{self._before} {self._text} {self._after}"

    def title(self) -> str:
        return self._title

    def type(self) -> str:
        return self._type

    def icon(self) -> str:
        return self._icon

    def before(self, text: str):
        self._before = text
        return self

    def set_title(self, text: str):
        self._title = text
        return self

    def after(self, text: str):
        self._after = text
        return self

    def info(self, text: str):
        self._type = "info"
        self._icon = "ph ph-info"
        self._text = text
        return self

    def warning(self, text: str):
        self._type = "warning"
        self._icon = "ph ph-warning-circle"
        self._text = text
        return self

    def error(self, text: str):
        self._type = "error"
        self._icon = "ph ph-warning-circle"
        self._text = text
        return self

    def success(self, text: str):
        self._type = "success"
        self._icon = "ph ph-check-circle"
        self._text = text
        return self

    def data(self):
        return {
            "message": self.text(),
            "type": self.type(),
            "icon": self.icon(),
            "title": self.title(),
        }

    def flash(self, request):
        if "flash" not in request.session:
            request.session["flash"] = []
        request.session["flash"].append(self.data())
