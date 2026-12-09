"""Vendor-neutral model provider interface."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator


class ProviderError(Exception):
    """Raised when a model service cannot fulfill a request."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ProviderCapabilities:
    context_limit: int
    supports_stream: bool


@dataclass
class ChatMessage:
    role: str
    content: str


class ModelProvider(ABC):
    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Declared context limit and streaming capability."""

    @abstractmethod
    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        stop_event: asyncio.Event | None = None,
        timeout: float = 30.0,
    ) -> AsyncIterator[str]:
        """Yield incremental text fragments from the model."""
