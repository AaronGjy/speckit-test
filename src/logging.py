"""Structured logging with redaction guarantees.

Log records contain model identifier, timing, token usage and error type only.
Message content and credentials are never logged.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|authorization|token)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+\S+"),
)


def redact(text: str | None) -> str:
    """Remove secret-looking fragments from arbitrary text."""
    if not text:
        return ""
    result = text
    for pattern in _SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("speckit")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


logger = configure_logging()


def log_model_call(
    *,
    model: str,
    duration_ms: float,
    token_count: int | None = None,
    error_type: str | None = None,
) -> None:
    """Emit a structured log line for a model invocation."""
    payload: dict[str, Any] = {
        "event": "model_call",
        "model": model,
        "duration_ms": round(duration_ms, 2),
        "token_count": token_count,
        "error_type": error_type,
    }
    logger.info(json.dumps(payload, ensure_ascii=False, sort_keys=True))
