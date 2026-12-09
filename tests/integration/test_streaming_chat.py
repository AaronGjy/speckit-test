"""End-to-end streaming chat integration test with a mock provider."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.models import MessageStatus
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class FakeProvider:
    capabilities = ProviderCapabilities(context_limit=8192, supports_stream=True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        for part in ("第一部分", "第二部分", "第三部分"):
            if stop_event is not None and stop_event.is_set():
                break
            yield part


def test_streaming_chat_delivers_increments_and_completes():
    storage = Storage(":memory:")
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FakeProvider(),
        storage=storage,
    )
    client = TestClient(app)
    conversation = client.post("/api/conversations").json()

    with client.stream(
        "POST",
        f"/api/conversations/{conversation['id']}/messages",
        json={"content": "讲个故事"},
    ) as response:
        body = "".join(response.iter_text())

    assert "第一部分" in body and "第三部分" in body
    assert "event: done" in body
    messages = storage.list_messages(conversation["id"])
    assistant = [m for m in messages if m.role == "assistant"][0]
    assert assistant.status == MessageStatus.COMPLETE
