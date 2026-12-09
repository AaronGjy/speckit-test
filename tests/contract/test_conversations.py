"""Contract tests for conversation CRUD endpoints."""

from fastapi.testclient import TestClient

from src.api import app, configure
from src.config import ModelConnection
from src.provider.base import ProviderCapabilities
from src.storage import Storage


class FakeProvider:
    capabilities = ProviderCapabilities(8192, True)

    async def stream(self, messages, *, stop_event=None, timeout=30.0):
        yield "ok"


def test_conversation_crud_contract():
    configure(
        config=ModelConnection("k", "http://localhost", "m"),
        provider=FakeProvider(),
        storage=Storage(":memory:"),
    )
    client = TestClient(app)

    created = client.post("/api/conversations")
    assert created.status_code == 201
    conversation = created.json()
    assert {"id", "title", "created_at"} <= set(conversation)

    patched = client.patch(
        f"/api/conversations/{conversation['id']}", json={"title": "我的标题"}
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "我的标题"

    listed = client.get("/api/conversations").json()
    assert listed[0]["title"] == "我的标题"
    assert {"id", "title", "updated_at", "status"} <= set(listed[0])
