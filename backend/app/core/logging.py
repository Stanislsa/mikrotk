from __future__ import annotations

import json
import logging
from contextvars import ContextVar
from datetime import datetime, timezone

request_id_context: ContextVar[str] = ContextVar("request_id", default="-")


class SafeJsonFormatter(logging.Formatter):
    """Sérialise uniquement des champs contrôlés ; ne rend pas le message/exc_info."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(record, "event", "application_event"),
            "request_id": request_id_context.get(),
        }
        subject_id = getattr(record, "subject_id", None)
        if isinstance(subject_id, str) and len(subject_id) <= 64:
            payload["subject_id"] = subject_id
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(SafeJsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


def security_event(event: str, subject_id: str | None = None) -> None:
    """Journalise uniquement un nom d'événement et, si fourni, un UUID interne."""
    logging.getLogger("security").info(
        "security_event", extra={"event": event, "subject_id": subject_id}
    )
