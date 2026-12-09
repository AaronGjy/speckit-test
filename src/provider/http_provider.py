"""OpenAI-compatible streaming HTTP provider.

Uses plain HTTP rather than a vendor SDK so switching endpoints never
requires changes to chat business logic.
"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

import httpx

from ..config import ModelConnection
from ..logging import log_model_call
from .base import ChatMessage, ModelProvider, ProviderCapabilities, ProviderError


class HttpStreamProvider(ModelProvider):
    def __init__(self, connection: ModelConnection) -> None:
        self._connection = connection

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            context_limit=self._connection.context_limit,
            supports_stream=self._connection.supports_stream,
        )

    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        stop_event: asyncio.Event | None = None,
        timeout: float = 30.0,
    ) -> AsyncIterator[str]:
        import time

        started = time.monotonic()
        payload = {
            "model": self._connection.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True,
        }
        headers = {
            "Authorization": f"Bearer {self._connection.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._connection.base_url}/chat/completions"
        token_count: int | None = None
        error_type: str | None = None

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", url, json=payload, headers=headers) as response:
                    if response.status_code >= 400:
                        error_type = f"http_{response.status_code}"
                        raise ProviderError(
                            "service_error",
                            f"模型服务返回 {response.status_code}，请稍后重试",
                        )
                    async for line in response.aiter_lines():
                        if stop_event is not None and stop_event.is_set():
                            break
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        delta = chunk.get("choices", [{}])[0].get("delta", {}).get("content")
                        if delta:
                            yield delta
                        usage = chunk.get("usage")
                        if usage and isinstance(usage.get("total_tokens"), int):
                            token_count = usage["total_tokens"]
        except ProviderError:
            raise
        except httpx.TimeoutException as exc:
            error_type = "timeout"
            raise ProviderError("timeout", "模型服务响应超时，请重试") from exc
        except httpx.HTTPError as exc:
            error_type = "network"
            raise ProviderError("service_error", "模型服务不可达，请检查配置或稍后重试") from exc
        finally:
            log_model_call(
                model=self._connection.model,
                duration_ms=(time.monotonic() - started) * 1000,
                token_count=token_count,
                error_type=error_type,
            )
