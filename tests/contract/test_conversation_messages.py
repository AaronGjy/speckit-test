"""Contract tests for the conversation message list endpoint."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class FakeProvider:
    capabilities = ProviderCapabilities(8192, True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        yield "ok"


def test_message_list_contract():
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FakeProvider(),
        storage=Storage(":memory:"),
    )
    client = TestClient(app)
    conversation = client.post("/api/conversations").json()
    with client.stream(
        "POST",
        f"/api/conversations/{conversation['id']}/messages",
        json={"content": "问题"},
    ) as response:
        "".join(response.iter_text())

    messages = client.get(f"/api/conversations/{conversation['id']}/messages").json()
    assert isinstance(messages, list)
    assert {"id", "role", "content", "status", "created_at"} <= set(messages[0])
    assert [m["role"] for m in messages] == ["user", "assistant"]
