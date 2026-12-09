"""SQLite persistence for conversations and messages."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .models import (
    Conversation,
    ConversationStatus,
    Message,
    MessageRole,
    MessageStatus,
)


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


class Storage:
    def __init__(self, db_path: Path | str = "chat.db") -> None:
        self.db_path = Path(db_path)
        is_memory = str(db_path) == ":memory:"
        if not is_memory:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        target = ":memory:" if is_memory else str(self.db_path)
        self._connection = sqlite3.connect(target, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row

    def _connect(self) -> sqlite3.Connection:
        return self._connection

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    retention_days INTEGER NOT NULL DEFAULT 30
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    token_count INTEGER,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, created_at);
                """
            )

    def create_conversation(self, conversation: Conversation) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO conversations VALUES (?, ?, ?, ?, ?, ?)",
                (
                    conversation.id,
                    conversation.title,
                    conversation.created_at.isoformat(),
                    conversation.updated_at.isoformat(),
                    conversation.status.value,
                    conversation.retention_days,
                ),
            )

    def list_conversations(self) -> list[Conversation]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [
            Conversation(
                id=row["id"],
                title=row["title"],
                created_at=_parse_dt(row["created_at"]),
                updated_at=_parse_dt(row["updated_at"]),
                status=ConversationStatus(row["status"]),
                retention_days=row["retention_days"],
            )
            for row in rows
        ]

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
        if row is None:
            return None
        return Conversation(
            id=row["id"],
            title=row["title"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
            status=ConversationStatus(row["status"]),
            retention_days=row["retention_days"],
        )

    def update_conversation(
        self, conversation_id: str, *, title: str | None = None, touch: bool = False
    ) -> None:
        fields: list[str] = []
        values: list[Any] = []
        if title is not None:
            fields.append("title = ?")
            values.append(title)
        if touch:
            fields.append("updated_at = ?")
            values.append(datetime.now(timezone.utc).isoformat())
        if not fields:
            return
        values.append(conversation_id)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE conversations SET {', '.join(fields)} WHERE id = ?", values
            )

    def delete_conversation(self, conversation_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    def add_message(self, message: Message) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    message.id,
                    message.conversation_id,
                    message.role.value,
                    message.content,
                    message.created_at.isoformat(),
                    message.status.value,
                    message.token_count,
                ),
            )

    def list_messages(self, conversation_id: str) -> list[Message]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at",
                (conversation_id,),
            ).fetchall()
        return [self._row_to_message(row) for row in rows]

    def get_message(self, message_id: str) -> Message | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM messages WHERE id = ?", (message_id,)
            ).fetchone()
        return self._row_to_message(row) if row else None

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> Message:
        return Message(
            id=row["id"],
            conversation_id=row["conversation_id"],
            role=MessageRole(row["role"]),
            content=row["content"],
            created_at=_parse_dt(row["created_at"]),
            status=MessageStatus(row["status"]),
            token_count=row["token_count"],
        )

    def update_message(
        self,
        message_id: str,
        *,
        content: str | None = None,
        status: MessageStatus | None = None,
        token_count: int | None = None,
    ) -> None:
        fields: list[str] = []
        values: list[Any] = []
        if content is not None:
            fields.append("content = ?")
            values.append(content)
        if status is not None:
            fields.append("status = ?")
            values.append(status.value)
        if token_count is not None:
            fields.append("token_count = ?")
            values.append(token_count)
        if not fields:
            return
        values.append(message_id)
        with self._connect() as conn:
            conn.execute(f"UPDATE messages SET {', '.join(fields)} WHERE id = ?", values)

    def cleanup_expired(self) -> int:
        """Delete conversations whose retention window has elapsed."""
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                DELETE FROM conversations
                WHERE datetime(created_at, '+' || retention_days || ' days') <= datetime(?)
                """,
                (now,),
            )
            return cursor.rowcount
