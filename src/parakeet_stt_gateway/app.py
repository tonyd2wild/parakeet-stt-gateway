from __future__ import annotations

import hmac
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse

from . import __version__
from .backends import TranscriptionBackend, build_backend
from .config import Settings, get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.backend = build_backend(settings)
    yield


app = FastAPI(
    title="Parakeet STT Gateway",
    version=__version__,
    description="OpenAI-compatible STT gateway with local Parakeet and OpenAI backends.",
    lifespan=lifespan,
)


def require_auth(authorization: str | None = Header(default=None)) -> None:
    settings: Settings = app.state.settings
    if not settings.gateway_api_key:
        return
    expected = f"Bearer {settings.gateway_api_key}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health")
async def health():
    backend: TranscriptionBackend = app.state.backend
    settings: Settings = app.state.settings
    return {"status": "ok", "backend": settings.backend, "model": backend.model_name}


@app.get("/v1/models", dependencies=[Depends(require_auth)])
async def models():
    backend: TranscriptionBackend = app.state.backend
    return {"object": "list", "data": [{"id": backend.model_name, "object": "model", "owned_by": "stt-gateway"}]}


@app.post("/v1/audio/transcriptions", dependencies=[Depends(require_auth)])
async def transcriptions(
    file: UploadFile = File(...),
    model: str | None = Form(default=None),
    language: str | None = Form(default=None),
    response_format: str = Form(default="json"),
):
    del model
    settings: Settings = app.state.settings
    limit = settings.max_upload_mb * 1024 * 1024
    audio = await file.read(limit + 1)
    if not audio:
        raise HTTPException(status_code=400, detail="Empty audio upload")
    if len(audio) > limit:
        raise HTTPException(status_code=413, detail=f"Audio exceeds {settings.max_upload_mb} MB")
    backend: TranscriptionBackend = app.state.backend
    started = time.perf_counter()
    try:
        text = await backend.transcribe(audio, file.filename or "audio.bin", language)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    elapsed = round(time.perf_counter() - started, 3)
    if response_format == "text":
        return PlainTextResponse(text)
    return {"text": text, "model": backend.model_name, "duration": elapsed}
