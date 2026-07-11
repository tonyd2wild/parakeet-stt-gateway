# Claude Code

Two ways to use the gateway from Claude Code:

- **Automatic (recommended):** a `PostToolUse` hook that transcribes an inbound
  voice memo the moment a channel plugin downloads it, and injects the transcript
  as context. The agent never has to decide to transcribe — it just reads the
  spoken words as text.
- **Manual:** a shell command or a small MCP tool the agent calls on demand.

## Automatic: PostToolUse hook

When a user sends a voice memo over a Claude Code channel plugin (Telegram,
Discord, etc.), the agent downloads it with that plugin's `download_attachment`
tool. A `PostToolUse` hook matched to that tool runs right after the download,
sends the audio to the gateway, and returns the transcript as
`additionalContext`.

### 1. Add the hook script

Copy [`examples/claude-code/transcribe_hook.py`](claude-code/transcribe_hook.py)
to `~/.claude/hooks/transcribe_hook.py` and make it executable:

```bash
mkdir -p ~/.claude/hooks
cp examples/claude-code/transcribe_hook.py ~/.claude/hooks/transcribe_hook.py
chmod +x ~/.claude/hooks/transcribe_hook.py
```

It reads the gateway settings from the environment and shells out to `curl`:

```bash
export STT_GATEWAY_URL=http://127.0.0.1:8083/v1
export STT_GATEWAY_API_KEY=your-gateway-token
# optional: export STT_MODEL=mlx-community/parakeet-tdt-0.6b-v2
```

Put these in the environment Claude Code runs in (your shell profile or the
launch wrapper), not in the hook file. The script ignores non-audio downloads,
survives gateway hiccups, and always exits 0 so a transcription problem never
blocks the tool result.

### 2. Register it in settings

Add a `PostToolUse` hook to `~/.claude/settings.json` (or the project
`.claude/settings.json`). The `matcher` is the exact MCP tool name of your
channel plugin's download tool. Add one entry per channel you use:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "mcp__plugin_telegram_telegram__download_attachment",
        "hooks": [
          { "type": "command", "command": "~/.claude/hooks/transcribe_hook.py" }
        ]
      },
      {
        "matcher": "mcp__plugin_discord_discord__download_attachment",
        "hooks": [
          { "type": "command", "command": "~/.claude/hooks/transcribe_hook.py" }
        ]
      }
    ]
  }
}
```

The MCP tool name follows `mcp__plugin_<plugin>_<server>__<tool>`. Check yours
with `/mcp` or in the plugin's docs; the official Telegram and Discord channel
plugins use the names above.

### 3. Use it

Send a voice memo. The agent downloads it, the hook transcribes it through the
gateway, and the transcript arrives as context in the same turn. No restart is
needed — Claude Code picks up the hook on the next tool call.

## Manual: command

```bash
export STT_GATEWAY_URL=http://127.0.0.1:8083/v1
export STT_GATEWAY_API_KEY=your-gateway-token
python clients/transcribe.py recording.m4a
```

## Manual: MCP shape

A minimal MCP integration exposes one tool:

```text
transcribe_audio(file_path: string) -> string
```

The implementation validates the local file, uploads it to the gateway, and
returns the `text` field. Keep the gateway token in the MCP server environment,
not the tool schema or the model context.
