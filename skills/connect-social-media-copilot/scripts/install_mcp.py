#!/usr/bin/env python3
"""Register the bundled Social Media Copilot bridge with Codex."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path


DEFAULT_NAME = "social-media-copilot"
DEFAULT_BASE_URL = "http://127.0.0.1:3000"
DEFAULT_ALLOWED_HOSTS = "xiaohongshu.com,douyin.com,kuaishou.com"


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description="Register the bundled Social Media Copilot stdio MCP bridge."
    )
    result.add_argument("--name", default=DEFAULT_NAME)
    result.add_argument("--base-url", default=DEFAULT_BASE_URL)
    result.add_argument("--allowed-hosts", default=DEFAULT_ALLOWED_HOSTS)
    result.add_argument(
        "--replace",
        action="store_true",
        help="Replace an existing MCP registration with the same name.",
    )
    result.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the registration command without changing Codex config.",
    )
    return result


def validate_url(value: str) -> str:
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("--base-url must be an absolute HTTP(S) URL")
    if parsed.username or parsed.password:
        raise ValueError("Do not embed credentials in --base-url")
    return value.rstrip("/")


def command(args: argparse.Namespace) -> list[str]:
    bridge = Path(__file__).with_name("mcp_server.py").resolve()
    return [
        "codex",
        "mcp",
        "add",
        args.name,
        "--env",
        f"SOCIAL_MEDIA_COPILOT_BASE_URL={validate_url(args.base_url)}",
        "--env",
        f"SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS={args.allowed_hosts}",
        "--",
        sys.executable,
        str(bridge),
    ]


def main() -> int:
    args = parser().parse_args()
    if not args.name.strip():
        raise SystemExit("--name cannot be empty")
    if not args.allowed_hosts.strip():
        raise SystemExit("--allowed-hosts cannot be empty")
    add_command = command(args)
    if args.dry_run:
        print(json.dumps(add_command, ensure_ascii=False))
        return 0
    if shutil.which("codex") is None:
        raise SystemExit("codex CLI was not found on PATH")

    existing = subprocess.run(
        ["codex", "mcp", "get", args.name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    ).returncode == 0
    if existing and not args.replace:
        print(
            f"MCP server {args.name!r} already exists. "
            "Use --replace only after reviewing the existing registration.",
            file=sys.stderr,
        )
        return 2
    if existing:
        subprocess.run(["codex", "mcp", "remove", args.name], check=True)

    subprocess.run(add_command, check=True)
    print(f"Registered {args.name!r} with bridge {add_command[-1]}")
    print("Start a new Codex task, then call social_media_health.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
