# Claude Code

Claude Code can use the gateway through a shell command or an MCP wrapper.

## Command

```bash
export STT_GATEWAY_URL=http://127.0.0.1:8083/v1
export STT_GATEWAY_API_KEY=your-gateway-token
python clients/transcribe.py recording.m4a
```

## MCP shape

A minimal MCP integration should expose one tool:

```text
transcribe_audio(file_path: string) -> string
```

The implementation validates the local file, uploads it to the gateway, and returns the `text` field. Keep the gateway token in the MCP server environment, not the tool schema or Claude context.
