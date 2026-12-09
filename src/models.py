"""Core domain entities for the chat feature."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ConversationStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class MessageStatus(str, Enum):
    STREAMING = "streaming"
    COMPLETE = "complete"
    INTERRUPTED = "interrupted"
    FAILED = "failed"


@dataclass
class Conversation:
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    status: ConversationStatus = ConversationStatus.ACTIVE
    retention_days: int = 30

    def __post_init__(self) -> None:
        if not 1 <= len(self.title) <= 200:
            raise ValueError("title 长度必须在 1-200 字符之间")
        if self.updated_at < self.created_at:
            raise ValueError("updated_at 不能早于 created_at")

    @property
    def retention_expires_at(self) -> datetime:
        return self.created_at + timedelta(days=self.retention_days)

    @classmethod
    def create(cls, title: str = "新会话", retention_days: int = 30) -> "Conversation":
        now = utcnow()
        return cls(
            id=str(uuid.uuid4()),
            title=title[:200] or "新会话",
            created_at=now,
            updated_at=now,
            retention_days=retention_days,
        )


@dataclass
class Message:
    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime
    status: MessageStatus = MessageStatus.COMPLETE
    token_count: int | None = None

    def __post_init__(self) -> None:
        if self.role == MessageRole.USER and len(self.content) > 4000:
            raise ValueError("用户消息长度不能超过 4000 字符")

    @classmethod
    def create(
        cls,
        conversation_id: str,
        role: MessageRole,
        content: str,
        status: MessageStatus = MessageStatus.COMPLETE,
    ) -> "Message":
        return cls(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=utcnow(),
            status=status,
        )


@dataclass
class ContextWindow:
    system_prompt_version: str = "v1"
    token_budget: int = 8192
    included_message_ids: list[str] = field(default_factory=list)
    truncated: bool = False
    strategy: str = "keep-recent"


@dataclass
class ChatMessage:
    role: MessageRole
    content: str
    id: str = ""
