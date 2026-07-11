# Hermes Agent

Hermes supports OpenAI-compatible STT endpoints.

```yaml
stt:
  enabled: true
  provider: openai
  openai:
    model: mlx-community/parakeet-tdt-0.6b-v2
    base_url: http://127.0.0.1:8083/v1
```

Store the gateway token in the profile's private `.env` using the credential mechanism supported by your Hermes version. Current Hermes releases can use:

```env
VOICE_TOOLS_OPENAI_KEY=your-gateway-token
STT_OPENAI_BASE_URL=http://127.0.0.1:8083/v1
```

Restart only the affected Hermes gateway and send a real voice note. The channel adapter should download the audio, transcribe it before the agent turn, and pass the transcript in as user text.

The `openai` provider name describes the wire protocol. When this repository runs with `STT_BACKEND=parakeet`, transcription remains local.
