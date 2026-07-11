# Security Policy

## Reporting

Please report security issues privately to the repository owner instead of opening a public issue with exploit details.

## Deployment rules

- Never commit `.env` or API keys.
- Set `STT_GATEWAY_API_KEY` before binding to any non-loopback address.
- Prefer a private network such as Tailscale, WireGuard, or a protected LAN.
- Do not expose this service directly to the public internet without TLS, rate limiting, request logging controls, and an authenticated reverse proxy.
- Rotate the gateway token if it appears in logs, chat, screenshots, or source control.
- Treat uploaded audio as sensitive user content.

## Data handling

Local Parakeet mode writes audio only inside temporary directories. The files are removed when each request finishes. OpenAI mode forwards the uploaded audio to the configured upstream API, so that provider's data policies apply.

## Supported versions

Security fixes are applied to the latest release on the default branch.
