"""Integration tests for recovery after a model service failure."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities, ProviderError
from src.storage import Storage


class FlakyProvider:
    capabilities = ProviderCapabilities(8192, True)

    def __init__(self) -> None:
        self.calls = 0

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        self.calls += 1
        if self.calls == 1:
            raise ProviderError("service_error", "模型服务不可达")
        yield "恢复成功"


def test_retry_after_failure_succeeds():
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FlakyProvider(),
        storage=Storage(":memory:"),
    )
    client = TestClient(app)
    conversation = client.post("/api/conversations").json()
    url = f"/api/conversations/{conversation['id']}/messages"

    with client.stream("POST", url, json={"content": "第一次"}) as response:
        assert "event: error" in "".join(response.iter_text())
    with client.stream("POST", url, json={"content": "重试"}) as response:
        body = "".join(response.iter_text())

    assert "event: done" in body
    assert "恢复成功" in body
