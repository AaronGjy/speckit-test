"""Integration tests for multi-turn context and conversation isolation."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class RecordingProvider:
    capabilities = ProviderCapabilities(8192, True)

    def __init__(self) -> None:
        self.seen: list[list[str]] = []

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        self.seen.append([m.content for m in messages])
        yield "收到"


def _send(client, conversation_id, content):
    with client.stream(
        "POST",
        f"/api/conversations/{conversation_id}/messages",
        json={"content": content},
    ) as response:
        return "".join(response.iter_text())


def test_context_continuity_and_isolation():
    provider = RecordingProvider()
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=provider,
        storage=Storage(":memory:"),
    )
    client = TestClient(app)
    a = client.post("/api/conversations").json()["id"]
    b = client.post("/api/conversations").json()["id"]

    _send(client, a, "我叫小明")
    _send(client, a, "我叫什么")
    _send(client, b, "我叫什么")

    assert "我叫小明" in provider.seen[1]
    assert "我叫小明" not in provider.seen[2]
