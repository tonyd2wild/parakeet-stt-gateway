import pytest

from parakeet_stt_gateway.config import Settings


def test_non_loopback_requires_gateway_key():
    settings = Settings(backend="parakeet", host="0.0.0.0", gateway_api_key="")
    with pytest.raises(ValueError, match="GATEWAY_API_KEY"):
        settings.validate_runtime()


def test_openai_requires_upstream_key():
    settings = Settings(backend="openai", openai_api_key="")
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        settings.validate_runtime()


def test_loopback_parakeet_is_valid():
    Settings(backend="parakeet", host="127.0.0.1").validate_runtime()
