import json
import logging
from datetime import datetime
from pathlib import Path

from ..config import settings


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=True)


def get_logger(name):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(settings.log_level.upper())
    log_dir = Path(settings.project_root / "logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "app.log"

    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def db_log(session, level, event, payload=None):
    from ..models import LogEntry

    payload_json = None
    if payload is not None:
        payload_json = json.dumps(payload, ensure_ascii=True)
    entry = LogEntry(level=level, event=event, payload_json=payload_json)
    session.add(entry)
