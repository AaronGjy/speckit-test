"""Environment-based model connection configuration.

Credentials are read into memory only and are never persisted.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values


class ConfigError(Exception):
    """Raised when model connection configuration is missing or invalid."""


@dataclass(frozen=True)
class ModelConnection:
    api_key: str
    base_url: str
    model: str
    context_limit: int = 8192
    supports_stream: bool = True


_REQUIRED = ("API_KEY", "BASE_URL", "MODEL")


def load_config(env_file: Path | str | None = None) -> ModelConnection:
    """Load configuration from environment, falling back to an env file.

    Environment variables take precedence over file values.
    """
    values: dict[str, str | None] = {}
    if env_file is not None:
        path = Path(env_file)
        if path.is_file():
            values.update(dotenv_values(path))

    collected: dict[str, str] = {}
    for key in _REQUIRED:
        raw = os.environ.get(key) or values.get(key)
        if not raw or not str(raw).strip():
            raise ConfigError(
                f"缺少配置项 {key}。请复制 .env.example 为 .env 并填写 API_KEY、"
                "BASE_URL 与 MODEL，或通过环境变量提供。"
            )
        collected[key] = str(raw).strip()

    limit_raw = os.environ.get("CONTEXT_LIMIT") or values.get("CONTEXT_LIMIT")
    try:
        context_limit = int(limit_raw) if limit_raw else 8192
    except (TypeError, ValueError) as exc:
        raise ConfigError("CONTEXT_LIMIT 必须是正整数") from exc
    if context_limit <= 0:
        raise ConfigError("CONTEXT_LIMIT 必须是正整数")

    return ModelConnection(
        api_key=collected["API_KEY"],
        base_url=collected["BASE_URL"].rstrip("/"),
        model=collected["MODEL"],
        context_limit=context_limit,
        supports_stream=True,
    )


def public_status(connection: ModelConnection) -> dict[str, object]:
    """Return a status payload that never exposes credentials or the endpoint."""
    return {
        "configured": True,
        "model": connection.model,
        "supports_stream": connection.supports_stream,
    }
