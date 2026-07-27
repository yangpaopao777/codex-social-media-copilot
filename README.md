# Codex Social Media Copilot

[![test](https://github.com/yangpaopao777/codex-social-media-copilot/actions/workflows/test.yml/badge.svg)](https://github.com/yangpaopao777/codex-social-media-copilot/actions/workflows/test.yml)

A GitHub-ready Codex Skill that connects Codex to the open-source [Social Media Copilot Server](https://github.com/iszhouhua/social-media-copilot/tree/server) through a dependency-free stdio MCP bridge.

It provides three Codex tools:

- `social_media_health`
- `social_media_request`
- `social_media_set_cookies`

The current upstream Server branch supports Xiaohongshu, Douyin, and Kuaishou.

## Install

Ask Codex to install the Skill from:

```text
https://github.com/yangpaopao777/codex-social-media-copilot/tree/main/skills/connect-social-media-copilot
```

Alternatively, place `skills/connect-social-media-copilot` in your Codex skills directory.

Then register the bundled MCP bridge:

```bash
python3 skills/connect-social-media-copilot/scripts/install_mcp.py
```

Start a new Codex task and ask:

```text
Use $connect-social-media-copilot to check the Social Media Copilot connection.
```

The Social Media Copilot HTTP Server and a connected browser worker must already be running. See the Skill's `references/server-setup.md` for supported deployment options.

## Test

```bash
python3 -m unittest discover -s tests -v
python3 /path/to/skill-creator/scripts/quick_validate.py \
  skills/connect-social-media-copilot
```

## Security

Do not commit cookies, tokens, browser profiles, logs, or raw authenticated API responses. Keep an unauthenticated Server on loopback; require TLS and authentication for remote access.

## Upstream License

This repository is licensed under GPL-3.0 to align with the upstream project. It does not bundle the upstream browser extension or Server; Social Media Copilot remains distributed separately under its own license and terms.
