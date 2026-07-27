---
name: connect-social-media-copilot
description: Connect Codex to the open-source Social Media Copilot Server through a bundled local MCP bridge. Use when users ask to install, configure, diagnose, or call the Social Media Copilot API from Codex; access Xiaohongshu, Douyin, or Kuaishou through that Server; check connected browser workers; or safely configure platform cookies. Also trigger for Chinese requests such as 社媒助手, 社媒助手接口, Codex 调用小红书/抖音/快手, 接入社媒 API, or 检查 connectedClients.
---

# Connect Social Media Copilot

Use the bundled dependency-free MCP bridge to connect Codex to the open-source Social Media Copilot Server. Treat the upstream Server as a request proxy: a connected Chrome extension worker is required for platform requests.

## Workflow

1. Check whether the MCP tools are available. Call `social_media_health` when present.
2. Require an HTTP success and `connectedClients >= 1` before platform requests.
3. If the tools are missing, run:

   ```bash
   python3 scripts/install_mcp.py
   ```

   If an existing registration points to a stale path, rerun with `--replace`. Tell the user to start a new Codex task after registration because active tasks do not reload tool definitions.
4. If the Server is unreachable or has no worker, read [server-setup.md](references/server-setup.md) and help the user start the Server plus browser worker.
5. Run `python3 scripts/check_setup.py` when diagnosing host-side reachability. A sandboxed shell can produce a false negative for `127.0.0.1`; prefer `social_media_health` from a fresh Codex task or run the diagnostic with the required localhost permission.

## Tool Use

- Use `social_media_health` before the first platform request in a task.
- Use `social_media_request` with the smallest necessary Axios-style fields: `url`, `method`, `params`, `data`, and `headers`.
- Use `social_media_set_cookies` only when the user explicitly authorizes setting or replacing cookies.
- Treat non-read platform calls as external side effects and obtain confirmation unless the user already authorized the exact action.
- Ask for a missing post ID, current request URL, token, or cookie only when it cannot be derived from user-provided context.

The open-source Server branch currently implements Xiaohongshu, Douyin, and Kuaishou. Do not claim Bilibili or TikTok support.

## Security

Never print, repeat, log, commit, or write platform cookies to project files. Do not read cookies from a browser profile unless the user explicitly authorizes that specific transfer. Do not bypass CAPTCHAs, login challenges, access controls, or platform restrictions.

Keep an unauthenticated upstream Server bound to loopback. For remote deployment, require TLS and authentication at a reverse proxy. Read [api-security.md](references/api-security.md) before changing host allowlists, using cookies, or exposing the Server remotely.

## Failure Mapping

- `socket连接为空` or HTTP 412: connect the browser extension worker.
- HTTP 500 timeout: the worker did not acknowledge within the upstream timeout.
- `Invalid platform`: the upstream extension does not implement the target platform.
- Blocked target host: change `SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS` only for an intended domain.
- Platform verification or slider challenge: ask the user to complete it; do not attempt a bypass.
