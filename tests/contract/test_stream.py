"""Contract tests for the streaming SSE endpoint."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class FakeProvider:
    capabilities = ProviderCapabilities(context_limit=8192, supports_stream=True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        yield "你好"
        yield "，世界"


def test_sse_stream_emits_delta_and_done():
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
        json={"content": "你好"},
    ) as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        body = "".join(response.iter_text())

    assert "event: delta" in body
    assert "event: done" in body
    assert "你好" in body
