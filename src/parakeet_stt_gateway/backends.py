from __future__ import annotations

import asyncio
import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path

import httpx

from .config import Settings


class TranscriptionBackend(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> str: ...


class ParakeetBackend(TranscriptionBackend):
    """Warm MLX Parakeet backend for Apple Silicon."""

    def __init__(self, settings: Settings):
        self.settings = settings
        try:
            from parakeet_mlx import from_pretrained
        except ImportError as exc:
            raise RuntimeError(
                "Local Parakeet mode requires the local-mlx extra: "
                "pip install 'parakeet-stt-gateway[local-mlx]'"
            ) from exc
        self._model = from_pretrained(settings.parakeet_model)
        self._lock = asyncio.Lock()

    @property
    def model_name(self) -> str:
        return self.settings.parakeet_model

    def _prepare_and_transcribe(self, audio: bytes, filename: str) -> str:
        suffix = Path(filename or "audio.bin").suffix or ".bin"
        with tempfile.TemporaryDirectory(prefix="stt-gateway-") as td:
            source = Path(td) / f"upload{suffix}"
            wav = Path(td) / "normalized.wav"
            source.write_bytes(audio)
            result = subprocess.run(
                [self.settings.ffmpeg_binary, "-y", "-i", str(source), "-ar", "16000", "-ac", "1", str(wav)],
                capture_output=True,
                text=True,
                timeout=self.settings.request_timeout,
            )
            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg conversion failed: {(result.stderr or result.stdout)[-500:]}")
            output = self._model.transcribe(str(wav))
            return (output.text if hasattr(output, "text") else str(output)).strip()

    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> str:
        del language
        # MLX streams are thread-local. Keep inference on the same event-loop thread
        # that loaded the warm model; the lock serializes requests safely.
        async with self._lock:
            return self._prepare_and_transcribe(audio, filename)


class OpenAIBackend(TranscriptionBackend):
    """Cloud transcription backend using an OpenAI-compatible API."""

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def model_name(self) -> str:
        return self.settings.openai_model

    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> str:
        data = {"model": self.settings.openai_model, "response_format": "json"}
        if language:
            data["language"] = language
        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        files = {"file": (filename or "audio.bin", audio, "application/octet-stream")}
        url = f"{self.settings.openai_base_url.rstrip('/')}/audio/transcriptions"
        async with httpx.AsyncClient(timeout=self.settings.request_timeout) as client:
            response = await client.post(url, headers=headers, data=data, files=files)
            response.raise_for_status()
            payload = response.json()
        text = payload.get("text")
        if not isinstance(text, str):
            raise RuntimeError("Upstream transcription response did not contain text")
        return text.strip()


def build_backend(settings: Settings) -> TranscriptionBackend:
    if settings.backend == "parakeet":
        return ParakeetBackend(settings)
    return OpenAIBackend(settings)
