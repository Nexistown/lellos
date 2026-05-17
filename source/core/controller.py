from source.core.view import View
from source.support.logger import Logger
from source.support.message import Message


class Controller:
    def __init__(self) -> None:
        self._view = View()
        self._message = Message()
        self.logger = Logger.get(self.__class__.__name__)
