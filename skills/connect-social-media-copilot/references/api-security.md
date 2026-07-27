# API and Security

## Contents

- MCP tools
- Host controls
- Credentials
- Remote deployment
- Platform controls

## MCP Tools

- `social_media_health`: call the Server health endpoint and report browser workers.
- `social_media_request`: forward an Axios-style request config to `POST /request`.
- `social_media_set_cookies`: send explicitly authorized cookies to `POST /cookies`.

The bridge defaults to `http://127.0.0.1:3000` and allows only subdomains of:

```text
xiaohongshu.com,douyin.com,kuaishou.com
```

## Host Controls

Set `SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS` to a comma-separated allowlist. Avoid `*`; use it only for controlled diagnostics with user approval. The bridge rejects non-HTTP URLs, embedded URL credentials, and unrelated target hosts.

## Credentials

Cookies are account credentials. Never place them in Git repositories, `.mcp.json`, Codex prompts, command history, screenshots, or logs. Send them only through `social_media_set_cookies` after explicit authorization.

The bundled installer intentionally does not accept tokens or cookies. Configure remote authentication separately using secret storage appropriate to the deployment.

## Remote Deployment

The upstream open-source Server has no native API authentication. Do not expose port 3000 directly. Put it behind TLS and authentication, restrict inbound networks, and review what headers and cookies the proxy forwards.

## Platform Controls

Respect platform terms, rate limits, access controls, and applicable law. Do not automate CAPTCHA solving, evade login challenges, fabricate authorization, or interpret a successful HTTP response as permission to collect or reuse content.
