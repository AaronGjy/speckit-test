"""FastAPI application skeleton with shared error handling and output filtering."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import ConfigError
from .logging import redact
from .provider.base import ProviderError

app = FastAPI(title="LLM Chat Streaming")


@app.exception_handler(ConfigError)
async def config_error_handler(_: Request, exc: ConfigError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"code": "config_missing", "message": redact(str(exc))},
    )


@app.exception_handler(ProviderError)
async def provider_error_handler(_: Request, exc: ProviderError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"code": exc.code, "message": exc.message},
    )


def filter_output(text: str) -> str:
    """Sanitize model output before it reaches the user."""
    return redact(text)


# --- API routes are registered below ---
import json

from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .config import public_status
from .provider.base import ModelProvider
from .service import ChatService
from .storage import Storage


class MessageRequest(BaseModel):
    content: str


class TitleRequest(BaseModel):
    title: str


def configure(*, config, provider: ModelProvider, storage: Storage) -> None:
    """Inject runtime dependencies (also used by tests)."""
    storage.initialize()
    app.state.service = ChatService(config, provider, storage)


def _service() -> ChatService:
    if not hasattr(app.state, "service"):
        from .config import load_config
        from .provider.http_provider import HttpStreamProvider

        root = Path(__file__).resolve().parent.parent
        connection = load_config(root / ".env")
        configure(
            config=connection,
            provider=HttpStreamProvider(connection),
            storage=Storage(root / "chat.db"),
        )
    return app.state.service


@app.get("/api/config/status")
def config_status() -> dict[str, object]:
    return public_status(_service().config)


@app.get("/api/conversations")
def list_conversations() -> list[dict[str, object]]:
    return [
        {
            "id": c.id,
            "title": c.title,
            "updated_at": c.updated_at.isoformat(),
            "status": c.status.value,
        }
        for c in _service().list_conversations()
    ]


@app.post("/api/conversations", status_code=201)
def create_conversation() -> dict[str, object]:
    conversation = _service().create_conversation()
    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
    }


@app.patch("/api/conversations/{conversation_id}")
def update_conversation(conversation_id: str, payload: TitleRequest) -> dict[str, object]:
    _service().update_title(conversation_id, payload.title)
    return {"id": conversation_id, "title": payload.title}


@app.get("/api/conversations/{conversation_id}/messages")
def list_messages(conversation_id: str) -> list[dict[str, object]]:
    return [
        {
            "id": m.id,
            "role": m.role.value,
            "content": m.content,
            "status": m.status.value,
            "created_at": m.created_at.isoformat(),
        }
        for m in _service().list_messages(conversation_id)
    ]


@app.post("/api/conversations/{conversation_id}/messages")
async def post_message(conversation_id: str, payload: MessageRequest) -> StreamingResponse:
    async def events():
        async for event in _service().stream_message(conversation_id, payload.content):
            yield f"event: {event['event']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@app.post("/api/messages/{message_id}/stop")
def stop_message(message_id: str) -> dict[str, object]:
    stopped = _service().stop(message_id)
    return {
        "message_id": message_id,
        "status": "interrupted" if stopped else "not_streaming",
    }


# --- Static frontend (registered last so API routes take precedence) ---
_web_dir = Path(__file__).resolve().parent.parent / "web"
if _web_dir.is_dir():
    app.mount("/", StaticFiles(directory=_web_dir, html=True), name="web")
