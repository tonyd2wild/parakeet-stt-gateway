#!/usr/bin/env python3
from __future__ import annotations

import argparse
import mimetypes
import os
from pathlib import Path

import httpx


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe audio through an STT gateway")
    parser.add_argument("audio")
    parser.add_argument("--base-url", default=os.getenv("STT_GATEWAY_URL", "http://127.0.0.1:8083/v1"))
    parser.add_argument("--api-key", default=os.getenv("STT_GATEWAY_API_KEY", ""))
    parser.add_argument("--model", default="mlx-community/parakeet-tdt-0.6b-v2")
    args = parser.parse_args()

    path = Path(args.audio).expanduser().resolve()
    if not path.exists():
        parser.error(f"Audio file does not exist: {path}")
    headers = {"Authorization": f"Bearer {args.api_key}"} if args.api_key else {}
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    with path.open("rb") as handle:
        response = httpx.post(
            f"{args.base_url.rstrip('/')}/audio/transcriptions",
            headers=headers,
            data={"model": args.model, "response_format": "json"},
            files={"file": (path.name, handle, mime)},
            timeout=180,
        )
    response.raise_for_status()
    print(response.json()["text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
