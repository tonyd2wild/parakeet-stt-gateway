# Parakeet STT Gateway

A private, OpenAI-compatible speech-to-text gateway for AI agents.

Run speech recognition locally with NVIDIA Parakeet on Apple Silicon, or use OpenAI's transcription API when local inference is not available. Clients always call the same endpoint:

```text
POST /v1/audio/transcriptions
```

That means Hermes, OpenClaw, Claude Code, custom bots, and ordinary OpenAI SDK clients can switch backends without changing their integration.

## Why this exists

Voice agents are faster when transcription happens in the ingestion layer, before the language model starts reasoning:

```text
voice message -> channel adapter -> STT gateway -> transcript -> one agent turn
```

Instead of:

```text
agent turn -> download tool -> agent turn -> transcription tool -> agent turn
```

The gateway keeps the local model warm, normalizes incoming audio with FFmpeg, authenticates remote clients, and returns a standard OpenAI-style response.

## Two modes

### 1. Local Parakeet mode

Best for privacy and repeated use. Audio stays on hardware you control.

Current local backend:

```text
mlx-community/parakeet-tdt-0.6b-v2
```

Requirements:

- Apple Silicon Mac for the MLX backend
- Python 3.10+
- FFmpeg
- Several GB of available memory is recommended for Python, MLX, model weights, and working audio. The model is often described as roughly 0.6B parameters, but real process memory is higher than the raw weight size.

Install:

```bash
brew install ffmpeg
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[local-mlx]'
cp .env.example .env
```

Configure `.env`:

```env
STT_BACKEND=parakeet
STT_HOST=127.0.0.1
STT_PORT=8083
STT_GATEWAY_API_KEY=replace-with-a-long-random-value
STT_PARAKEET_MODEL=mlx-community/parakeet-tdt-0.6b-v2
```

Start:

```bash
parakeet-stt-gateway
```

The model loads once and stays warm.

### 2. OpenAI mode

Best for machines that cannot run Parakeet locally. The gateway preserves the same API for agent clients while forwarding transcription to OpenAI.

Install:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Configure `.env`:

```env
STT_BACKEND=openai
STT_HOST=127.0.0.1
STT_PORT=8083
STT_GATEWAY_API_KEY=replace-with-a-long-random-value
STT_OPENAI_API_KEY=your-openai-api-key
STT_OPENAI_MODEL=gpt-4o-mini-transcribe
STT_OPENAI_BASE_URL=https://api.openai.com/v1
```

Start with the same command:

```bash
parakeet-stt-gateway
```

## API

### Health

```bash
curl http://127.0.0.1:8083/health
```

### Models

```bash
curl   -H "Authorization: Bearer $STT_GATEWAY_API_KEY"   http://127.0.0.1:8083/v1/models
```

### Transcribe

```bash
curl   -H "Authorization: Bearer $STT_GATEWAY_API_KEY"   -F "file=@voice-message.ogg"   -F "model=ignored-for-local-routing"   -F "response_format=json"   http://127.0.0.1:8083/v1/audio/transcriptions
```

Response:

```json
{
  "text": "Your transcript appears here.",
  "model": "mlx-community/parakeet-tdt-0.6b-v2",
  "duration": 1.234
}
```

Use `response_format=text` to receive plain text.

## OpenAI Python SDK

```python
from openai import OpenAI

client = OpenAI(
    api_key="your-gateway-token",
    base_url="http://127.0.0.1:8083/v1",
)

with open("voice-message.ogg", "rb") as audio:
    result = client.audio.transcriptions.create(
        model="mlx-community/parakeet-tdt-0.6b-v2",
        file=audio,
    )

print(result.text)
```

## Agent integrations

- [Hermes Agent](examples/hermes.md)
- [OpenClaw](examples/openclaw.md)
- [Claude Code and MCP](examples/claude-code.md)
- [Standalone Python client](clients/transcribe.py)

## Private remote access with Tailscale

Bind the gateway to your device's Tailscale IP instead of `0.0.0.0`:

```env
STT_HOST=100.x.y.z
STT_PORT=8083
STT_GATEWAY_API_KEY=a-long-random-secret
```

Then point remote clients at:

```text
http://100.x.y.z:8083/v1
```

A gateway API key is mandatory whenever the bind host is not loopback.

## Deployment

- [macOS launchd template](deploy/macos/com.example.parakeet-stt-gateway.plist)
- [Linux systemd template](deploy/linux/parakeet-stt-gateway.service)
- [OpenAI-mode Docker image](Dockerfile)

MLX local inference should run natively on macOS rather than inside Docker.

## Security defaults

- Non-loopback binding is rejected unless `STT_GATEWAY_API_KEY` is set.
- Authentication uses constant-time token comparison.
- Uploads are capped by `STT_MAX_UPLOAD_MB`.
- Audio uses temporary directories and is deleted after transcription.
- Tokens belong in `.env`, never source control.
- The server does not log authorization headers.

See [SECURITY.md](SECURITY.md).

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
ruff check .
```

## License

MIT
