#!/usr/bin/env python3
"""Check Social Media Copilot Server and browser-worker health."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.parse
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3000")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    parsed = urllib.parse.urlparse(args.base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        parser.error("--base-url must be an absolute HTTP(S) URL")

    url = args.base_url.rstrip("/") + "/health"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=args.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "url": url, "error": str(exc)}))
        return 1

    clients = payload.get("connectedClients")
    ok = payload.get("status") == "ok" and isinstance(clients, int) and clients >= 1
    print(json.dumps({"ok": ok, "url": url, "response": payload}, ensure_ascii=False))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
