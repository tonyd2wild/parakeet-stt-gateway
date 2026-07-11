# OpenClaw

The ideal OpenClaw integration runs in the channel ingestion layer before the agent reasoning turn.

```text
voice attachment
  -> download to temporary file
  -> POST to /v1/audio/transcriptions
  -> inject returned text as the user message
  -> delete temporary file
  -> start agent turn
```

Use `clients/transcribe.py` as a command integration:

```bash
export STT_GATEWAY_URL=http://127.0.0.1:8083/v1
export STT_GATEWAY_API_KEY=your-gateway-token
python clients/transcribe.py /tmp/incoming-voice.ogg
```

Suggested normalized message:

```text
[Voice message transcription]
<transcript>
```

Do not make the model choose whether to download and transcribe the attachment. Doing preprocessing in the adapter removes unnecessary model/tool round trips.
