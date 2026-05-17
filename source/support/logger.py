import logging
import os


class Logger:
    _configured = False

    @classmethod
    def setup(cls) -> None:
        if cls._configured:
            return
        level = os.getenv("LOG_LEVEL", "INFO").upper()
        logging.basicConfig(
            level=level,
            format="%(asctime)s %(levelname)-8s %(name)s %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        token = os.getenv("LOGTAIL_TOKEN")
        if token:
            from logtail import LogtailHandler
            handler = LogtailHandler(source_token=token)
            handler.setLevel(level)
            logging.root.addHandler(handler)
        cls._configured = True

    @staticmethod
    def get(name: str) -> logging.Logger:
        return logging.getLogger(name)
