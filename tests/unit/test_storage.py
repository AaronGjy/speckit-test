"""Unit tests for storage CRUD and retention cleanup."""

from src.models import Conversation, Message, MessageRole
from src.storage import Storage


def test_storage_crud_and_cleanup():
    storage = Storage(":memory:")
    storage.initialize()
    conversation = Conversation.create(retention_days=0)
    storage.create_conversation(conversation)

    message = Message.create(conversation.id, MessageRole.USER, "hello")
    storage.add_message(message)

    assert storage.list_messages(conversation.id)[0].content == "hello"
    assert storage.get_message(message.id) is not None
    assert storage.cleanup_expired() == 1
    assert storage.list_conversations() == []
