from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="STT_", extra="ignore")

    backend: str = "parakeet"
    host: str = "127.0.0.1"
    port: int = 8083
    gateway_api_key: str = ""
    max_upload_mb: int = 50
    ffmpeg_binary: str = "ffmpeg"

    parakeet_model: str = "mlx-community/parakeet-tdt-0.6b-v2"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini-transcribe"
    request_timeout: float = 120.0

    def validate_runtime(self) -> None:
        if self.backend not in {"parakeet", "openai"}:
            raise ValueError("STT_BACKEND must be 'parakeet' or 'openai'")
        if self.backend == "openai" and not self.openai_api_key:
            raise ValueError("STT_OPENAI_API_KEY is required for the OpenAI backend")
        if self.host not in {"127.0.0.1", "localhost", "::1"} and not self.gateway_api_key:
            raise ValueError("STT_GATEWAY_API_KEY is required when binding beyond loopback")
        if self.max_upload_mb < 1:
            raise ValueError("STT_MAX_UPLOAD_MB must be positive")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_runtime()
    return settings
