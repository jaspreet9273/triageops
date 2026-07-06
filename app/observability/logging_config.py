import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from app.security.pii_redaction import redact_pii

REDACTED_FIELDS = {"ticket_subject", "ticket_body", "suggested_response", "reasoning"}


class RedactingJSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        extra_fields = getattr(record, "extra_fields", None)
        if extra_fields:
            for key, value in extra_fields.items():
                if key in REDACTED_FIELDS and isinstance(value, str):
                    payload[key] = redact_pii(value)
                else:
                    payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(RedactingJSONFormatter())
    root_logger.addHandler(handler)


def log_agent_step(
    logger: logging.Logger,
    message: str,
    **fields: Any,
) -> None:
    logger.info(message, extra={"extra_fields": fields})
