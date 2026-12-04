import logging
import os

_LOG_LEVEL = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO)


class Logger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(_LOG_LEVEL)

        if self.logger.handlers:
            return

        handler = logging.StreamHandler()
        handler.setLevel(_LOG_LEVEL)
        handler.setFormatter(logging.Formatter("[ %(asctime)s ] - %(levelname)s - %(message)s"))
        self.logger.addHandler(handler)
        self.logger.propagate = False

    def get(self):
        return self.logger
