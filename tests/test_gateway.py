from __future__ import annotations

from fastapi.testclient import TestClient

from parakeet_stt_gateway.backends import TranscriptionBackend
from parakeet_stt_gateway.config import Settings


class FakeBackend(TranscriptionBackend):
    @property
    def model_name(self) -> str:
        return "fake-stt"

    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> str:
        assert audio
        assert filename
        return f"transcribed {len(audio)} bytes"


def client(monkeypatch, *, key="secret", max_mb=1):
    import parakeet_stt_gateway.app as module

    settings = Settings(
        backend="parakeet",
        host="127.0.0.1",
        gateway_api_key=key,
        max_upload_mb=max_mb,
    )
    monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.setattr(module, "build_backend", lambda _: FakeBackend())
    return TestClient(module.app)


def test_health(monkeypatch):
    with client(monkeypatch) as api:
        response = api.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "backend": "parakeet", "model": "fake-stt"}


def test_auth_required(monkeypatch):
    with client(monkeypatch) as api:
        response = api.post("/v1/audio/transcriptions", files={"file": ("a.wav", b"audio")})
        assert response.status_code == 401


def test_json_transcription(monkeypatch):
    with client(monkeypatch) as api:
        response = api.post(
            "/v1/audio/transcriptions",
            headers={"Authorization": "Bearer secret"},
            files={"file": ("a.wav", b"audio")},
            data={"response_format": "json"},
        )
        assert response.status_code == 200
        assert response.json()["text"] == "transcribed 5 bytes"
        assert response.json()["model"] == "fake-stt"


def test_text_transcription(monkeypatch):
    with client(monkeypatch) as api:
        response = api.post(
            "/v1/audio/transcriptions",
            headers={"Authorization": "Bearer secret"},
            files={"file": ("a.wav", b"audio")},
            data={"response_format": "text"},
        )
        assert response.status_code == 200
        assert response.text == "transcribed 5 bytes"


def test_empty_upload_rejected(monkeypatch):
    with client(monkeypatch) as api:
        response = api.post(
            "/v1/audio/transcriptions",
            headers={"Authorization": "Bearer secret"},
            files={"file": ("a.wav", b"")},
        )
        assert response.status_code == 400


def test_models(monkeypatch):
    with client(monkeypatch) as api:
        response = api.get("/v1/models", headers={"Authorization": "Bearer secret"})
        assert response.status_code == 200
        assert response.json()["data"][0]["id"] == "fake-stt"
