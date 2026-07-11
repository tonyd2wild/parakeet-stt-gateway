#!/usr/bin/env python3
"""Claude Code PostToolUse hook: auto-transcribe channel voice memos.

Fires after a channel plugin's ``download_attachment`` tool returns. If the
downloaded file is audio, it is sent to the parakeet-stt-gateway
(OpenAI-compatible ``/v1/audio/transcriptions``) and the transcript is injected
back as ``additionalContext`` so the agent reads the spoken words as if the user
had typed them. No model reasoning is spent deciding whether to transcribe.

Configuration (environment variables, never hard-code secrets):
  STT_GATEWAY_URL      Gateway base URL, e.g. http://127.0.0.1:8083/v1
  STT_GATEWAY_API_KEY  Bearer token for the gateway
  STT_MODEL            Optional model id (default: mlx-community/parakeet-tdt-0.6b-v2)

Register it in ~/.claude/settings.json — see examples/claude-code.md.
Always exits 0 so a transcription hiccup never blocks the tool result.
"""
import sys
import os
import re
import json
import subprocess

GATEWAY = os.environ.get("STT_GATEWAY_URL", "http://127.0.0.1:8083/v1").rstrip("/")
API_KEY = os.environ.get("STT_GATEWAY_API_KEY", "")
MODEL = os.environ.get("STT_MODEL", "mlx-community/parakeet-tdt-0.6b-v2")
AUDIO_EXTS = (".oga", ".ogg", ".opus", ".mp3", ".m4a", ".wav", ".aac", ".flac", ".webm")


def emit(context):
    """Print the additionalContext JSON (if any) and exit 0."""
    if context:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": context,
            }
        }))
    sys.exit(0)


def find_audio(data, raw):
    """Locate the downloaded audio path across tool-output field variants."""
    candidates = []
    for k in ("tool_output", "tool_response", "tool_input"):
        v = data.get(k) if isinstance(data, dict) else None
        if isinstance(v, str):
            candidates.append(v)
        elif isinstance(v, dict):
            for vk in ("file_path", "path", "result", "output"):
                if isinstance(v.get(vk), str):
                    candidates.append(v[vk])
    # regex fallback: any absolute path ending in an audio extension
    candidates += re.findall(r'(/[^\s"\']+\.(?:oga|ogg|opus|mp3|m4a|wav|aac|flac|webm))', raw)
    for c in candidates:
        if c and c.lower().endswith(AUDIO_EXTS) and os.path.isfile(c):
            return c
    return None


def main():
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except Exception:
        emit(None)

    audio = find_audio(data, raw)
    if not audio:
        emit(None)  # not an audio download -> inject nothing

    text = ""
    try:
        result = subprocess.run(
            [
                "curl", "-sS", "-m", "120",
                f"{GATEWAY}/audio/transcriptions",
                "-H", f"Authorization: Bearer {API_KEY}",
                "-F", f"file=@{audio}",
                "-F", f"model={MODEL}",
                "-F", "response_format=json",
            ],
            capture_output=True, text=True, timeout=130,
        )
        resp = json.loads(result.stdout or "{}")
        text = (resp.get("text") or "").strip()
    except Exception as err:
        emit(f"[Voice memo received but transcription failed: {err}. Audio file: {audio}]")

    if not text:
        emit("[Voice memo received but transcription returned empty. "
             "Check the gateway (curl $STT_GATEWAY_URL/../health).]")

    emit('The user sent a VOICE MEMO, auto-transcribed via parakeet-stt-gateway '
         '(respond to what they said, do not narrate the transcription):\n\n'
         f'"{text}"')


if __name__ == "__main__":
    main()
