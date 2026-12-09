"""Business orchestration for conversations and streaming replies."""

from __future__ import annotations

import asyncio
from typing import AsyncIterator

from .config import ModelConnection
from .context import assemble_context
from .models import (
    ChatMessage,
    Conversation,
    Message,
    MessageRole,
    MessageStatus,
)
from .provider.base import ModelProvider, ProviderError
from .storage import Storage


class ChatService:
    def __init__(
        self,
        config: ModelConnection,
        provider: ModelProvider,
        storage: Storage,
    ) -> None:
        self.config = config
        self.provider = provider
        self.storage = storage
        self.stop_events: dict[str, asyncio.Event] = {}

    def create_conversation(self) -> Conversation:
        conversation = Conversation.create()
        self.storage.create_conversation(conversation)
        return conversation

    def list_conversations(self) -> list[Conversation]:
        return self.storage.list_conversations()

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        return self.storage.get_conversation(conversation_id)

    def update_title(self, conversation_id: str, title: str) -> None:
        if not 1 <= len(title) <= 200:
            raise ValueError("title 长度必须在 1-200 字符之间")
        self.storage.update_conversation(conversation_id, title=title, touch=True)

    def list_messages(self, conversation_id: str) -> list[Message]:
        return self.storage.list_messages(conversation_id)

    def stop(self, message_id: str) -> bool:
        event = self.stop_events.get(message_id)
        if event is None:
            return False
        event.set()
        return True

    def _interrupt_streaming(self, conversation_id: str) -> None:
        for message in self.storage.list_messages(conversation_id):
            if message.status == MessageStatus.STREAMING:
                self.storage.update_message(
                    message.id, status=MessageStatus.INTERRUPTED
                )
                self.stop_events.pop(message.id, None)

    async def stream_message(
        self, conversation_id: str, content: str
    ) -> AsyncIterator[dict[str, object]]:
        if self.get_conversation(conversation_id) is None:
            yield {"event": "error", "code": "not_found", "message": "会话不存在"}
            return
        if not content.strip():
            yield {"event": "error", "code": "empty", "message": "消息不能为空"}
            return
        if len(content) > 4000:
            yield {"event": "error", "code": "too_long", "message": "消息长度不能超过 4000 字符"}
            return

        conversation = self.get_conversation(conversation_id)
        existing_messages = self.storage.list_messages(conversation_id)
        if (
            conversation is not None
            and conversation.title == "新会话"
            and not any(m.role == MessageRole.USER for m in existing_messages)
        ):
            self.update_title(conversation_id, content[:200])

        self._interrupt_streaming(conversation_id)
        user_message = Message.create(conversation_id, MessageRole.USER, content)
        assistant = Message.create(
            conversation_id, MessageRole.ASSISTANT, "", MessageStatus.STREAMING
        )
        self.storage.add_message(user_message)
        self.storage.add_message(assistant)
        self.storage.update_conversation(conversation_id, touch=True)

        history = self.storage.list_messages(conversation_id)
        window = assemble_context(
            [
                ChatMessage(role=m.role.value, content=m.content, id=m.id)
                for m in history
                if m.content
            ],
            token_budget=self.config.context_limit,
            context_limit=self.provider.capabilities.context_limit,
        )
        if window.truncated:
            yield {
                "event": "notice",
                "text": "上下文已裁剪，完整历史仍可查看",
            }

        stop_event = asyncio.Event()
        self.stop_events[assistant.id] = stop_event
        collected: list[str] = []
        final_status = MessageStatus.COMPLETE
        error_code: str | None = None
        error_message: str | None = None

        try:
            async for chunk in self.provider.stream(
                [
                    ChatMessage(role=m.role.value, content=m.content)
                    for m in history
                    if m.content
                ],
                stop_event=stop_event,
            ):
                if stop_event.is_set():
                    final_status = MessageStatus.INTERRUPTED
                    break
                collected.append(chunk)
                yield {"event": "delta", "text": chunk}
        except ProviderError as exc:
            final_status = MessageStatus.FAILED
            error_code = exc.code
            error_message = exc.message
        finally:
            self.stop_events.pop(assistant.id, None)

        text = "".join(collected)
        self.storage.update_message(
            assistant.id,
            content=text,
            status=final_status,
        )

        if final_status == MessageStatus.INTERRUPTED:
            yield {
                "event": "interrupted",
                "message_id": assistant.id,
                "reason": "user_stop",
            }
        elif final_status == MessageStatus.FAILED:
            yield {
                "event": "error",
                "code": error_code or "service_error",
                "message": error_message or "模型服务不可用",
            }
        else:
            yield {"event": "done", "message_id": assistant.id, "status": "complete"}
