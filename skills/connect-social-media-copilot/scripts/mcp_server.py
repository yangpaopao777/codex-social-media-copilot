#!/usr/bin/env python3
"""Dependency-free stdio MCP bridge for Social Media Copilot Server."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


SERVER_NAME = "social-media-copilot"
SERVER_VERSION = "0.1.0"
DEFAULT_ALLOWED_HOSTS = (
    "xiaohongshu.com,douyin.com,kuaishou.com"
)


class BridgeError(Exception):
    pass


def env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
    except ValueError as exc:
        raise BridgeError(f"{name} must be an integer") from exc
    return max(minimum, min(value, maximum))


def base_url() -> str:
    value = os.environ.get(
        "SOCIAL_MEDIA_COPILOT_BASE_URL", "http://127.0.0.1:3000"
    ).rstrip("/")
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise BridgeError("SOCIAL_MEDIA_COPILOT_BASE_URL must be an HTTP(S) URL")
    if parsed.username or parsed.password:
        raise BridgeError("Do not embed credentials in SOCIAL_MEDIA_COPILOT_BASE_URL")
    return value


def allowed_target(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise BridgeError("Target url must be an absolute HTTP(S) URL")
    configured = os.environ.get(
        "SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS", DEFAULT_ALLOWED_HOSTS
    )
    allowed = [item.strip().lower().lstrip(".") for item in configured.split(",")]
    host = parsed.hostname.lower().rstrip(".")
    if "*" not in allowed and not any(
        host == item or host.endswith("." + item) for item in allowed if item
    ):
        raise BridgeError(
            f"Target host {host!r} is blocked. Add it to "
            "SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS if intentional."
        )


def request_headers() -> dict[str, str]:
    headers = {"Accept": "application/json, text/plain;q=0.9"}
    token = os.environ.get("SOCIAL_MEDIA_COPILOT_API_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def upstream(path: str, payload: Any | None = None) -> tuple[int, Any]:
    timeout = env_int("SOCIAL_MEDIA_COPILOT_TIMEOUT_SECONDS", 30, 1, 120)
    headers = request_headers()
    data = None
    method = "GET"
    if payload is not None:
        method = "POST"
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        base_url() + path, data=data, headers=headers, method=method
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as response:
            raw = response.read()
            status = response.status
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
        content_type = exc.headers.get("Content-Type", "") if exc.headers else ""
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise BridgeError(
            f"Cannot reach Social Media Copilot at {base_url()}: {reason}"
        ) from exc

    text = raw.decode("utf-8", errors="replace")
    if "json" in content_type.lower() or text[:1] in {"{", "["}:
        try:
            return status, json.loads(text)
        except json.JSONDecodeError:
            pass
    return status, text


def limited_text(value: Any) -> tuple[str, bool]:
    rendered = value if isinstance(value, str) else json.dumps(
        value, ensure_ascii=False, indent=2
    )
    maximum = env_int(
        "SOCIAL_MEDIA_COPILOT_MAX_OUTPUT_CHARS", 200_000, 1_000, 1_000_000
    )
    if len(rendered) <= maximum:
        return rendered, False
    return rendered[:maximum] + "\n...[response truncated by MCP bridge]", True


def tool_result(status: int, value: Any) -> dict[str, Any]:
    rendered, truncated = limited_text(value)
    result: dict[str, Any] = {
        "content": [{"type": "text", "text": rendered}],
        "isError": not 200 <= status < 300,
    }
    if not truncated and isinstance(value, dict):
        result["structuredContent"] = value
    return result


TOOLS = [
    {
        "name": "social_media_health",
        "title": "Check Social Media Copilot Server",
        "description": (
            "Check whether the configured Social Media Copilot HTTP server is reachable "
            "and, when supported by the Server, report connected browser workers."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "social_media_request",
        "title": "Request Social Media Platform Data",
        "description": (
            "Send an Axios-style request config to Social Media Copilot /request. "
            "Use only for a supported platform endpoint the user intends to access."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["url"],
            "properties": {
                "url": {"type": "string", "format": "uri"},
                "method": {"type": "string", "default": "GET"},
                "params": {"type": "object"},
                "data": {},
                "headers": {"type": "object"},
                "timeout": {"type": "number"},
                "responseType": {"type": "string"},
            },
            "additionalProperties": True,
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    },
    {
        "name": "social_media_set_cookies",
        "title": "Set Social Media Platform Cookies",
        "description": (
            "Set cookies in the browser worker connected to Social Media Copilot. "
            "Cookie values are sensitive credentials and must come from the user."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["url", "cookies"],
            "properties": {
                "url": {"type": "string", "format": "uri"},
                "cookies": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "domain": {"type": "string"},
                            "name": {"type": "string"},
                            "value": {"type": "string"},
                            "path": {"type": "string"},
                            "expirationDate": {"type": "number"},
                            "httpOnly": {"type": "boolean"},
                            "secure": {"type": "boolean"},
                            "sameSite": {"type": "string"},
                            "storeId": {"type": "string"},
                            "partitionKey": {"type": "object"},
                        },
                        "additionalProperties": True,
                    },
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    },
]


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "social_media_health":
        status, value = upstream("/health")
        if status == 404:
            status, value = upstream("/")
        return tool_result(
            status,
            {"status": status, "response": value, "baseUrl": base_url()},
        )
    if name == "social_media_request":
        url = arguments.get("url")
        if not isinstance(url, str) or not url:
            raise BridgeError("url is required")
        allowed_target(url)
        status, value = upstream("/request", arguments)
        return tool_result(status, value)
    if name == "social_media_set_cookies":
        url = arguments.get("url")
        cookies = arguments.get("cookies")
        if not isinstance(url, str) or not url:
            raise BridgeError("url is required")
        if not isinstance(cookies, list):
            raise BridgeError("cookies must be an array")
        allowed_target(url)
        status, value = upstream("/cookies", {"url": url, "cookies": cookies})
        return tool_result(status, value)
    raise BridgeError(f"Unknown tool: {name}")


def response_for(message: dict[str, Any]) -> dict[str, Any] | None:
    if "id" not in message:
        return None
    request_id = message["id"]
    method = message.get("method")
    try:
        if method == "initialize":
            requested = message.get("params", {}).get("protocolVersion")
            result = {
                "protocolVersion": requested or "2025-03-26",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = message.get("params") or {}
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                raise BridgeError("Tool arguments must be an object")
            result = call_tool(str(params.get("name", "")), arguments)
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    except BridgeError as exc:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True,
            },
        }
    except Exception as exc:  # Keep protocol errors off stdout.
        print(f"Unhandled MCP bridge error: {exc}", file=sys.stderr, flush=True)
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32603, "message": "Internal MCP bridge error"},
        }


def main() -> None:
    for raw_line in sys.stdin.buffer:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(raw_line)
            if not isinstance(message, dict):
                raise ValueError("message must be an object")
            response = response_for(message)
            if response is not None:
                encoded = json.dumps(
                    response, ensure_ascii=False, separators=(",", ":")
                )
                sys.stdout.write(encoded + "\n")
                sys.stdout.flush()
        except (json.JSONDecodeError, ValueError) as exc:
            error = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(error, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
