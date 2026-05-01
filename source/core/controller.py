from source.core.view import View
from source.support.message import Message


class Controller:
    def __init__(self) -> None:
        self._view = View()
        self._message = Message()
