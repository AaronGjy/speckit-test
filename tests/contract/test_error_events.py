"""Contract tests for SSE error and interrupted events."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities, ProviderError
from src.storage import Storage


class FailingProvider:
    capabilities = ProviderCapabilities(8192, True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        raise ProviderError("timeout", "模型服务响应超时，请重试")
        yield ""


def test_error_event_contract():
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FailingProvider(),
        storage=Storage(":memory:"),
    )
    client = TestClient(app)
    conversation = client.post("/api/conversations").json()
    with client.stream(
        "POST",
        f"/api/conversations/{conversation['id']}/messages",
        json={"content": "你好"},
    ) as response:
        body = "".join(response.iter_text())

    assert "event: error" in body
    assert "timeout" in body


def test_stop_endpoint_contract():
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FailingProvider(),
        storage=Storage(":memory:"),
    )
    client = TestClient(app)
    result = client.post("/api/messages/not-running/stop").json()
    assert result["status"] == "not_streaming"
