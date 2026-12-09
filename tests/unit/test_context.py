"""Snapshot tests for deterministic context assembly."""

from src.context import assemble_context
from src.models import ChatMessage, MessageRole


def test_context_keeps_recent_messages_and_marks_truncation():
    messages = [
        ChatMessage(role=MessageRole.USER, content=f"消息{i}", id=f"m{i}")
        for i in range(10)
    ]
    window = assemble_context(messages, token_budget=20, context_limit=20)

    assert window.strategy == "keep-recent"
    assert window.token_budget == 20
    assert window.system_prompt_version == "v1"
    assert window.truncated is True
    assert len(window.included_message_ids) < len(messages)
    assert window.included_message_ids[-1] == "m9"
