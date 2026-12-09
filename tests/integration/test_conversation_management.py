"""Integration tests for conversation switching and generated titles."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class FakeProvider:
    capabilities = ProviderCapabilities(8192, True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        yield "回复"


def test_title_generated_from_first_message():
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
        json={"content": "如何学习 Python"},
    ) as response:
        "".join(response.iter_text())

    listed = client.get("/api/conversations").json()
    assert listed[0]["title"] == "如何学习 Python"

    patched = client.patch(
        f"/api/conversations/{conversation['id']}", json={"title": "自定义标题"}
    )
    assert patched.json()["title"] == "自定义标题"
