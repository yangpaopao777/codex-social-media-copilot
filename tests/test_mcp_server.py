from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER = (
    ROOT
    / "skills"
    / "connect-social-media-copilot"
    / "scripts"
    / "mcp_server.py"
)


class MockHandler(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, _format, *_args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Hello World!")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length))
        self.__class__.requests.append(
            (self.path, payload, self.headers.get("Authorization"))
        )
        if self.path == "/request":
            body = {"ok": True, "echo": payload}
        elif self.path == "/cookies":
            body = {"ok": True, "count": len(payload["cookies"])}
        else:
            self.send_error(404)
            return
        encoded = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class McpBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        env = os.environ.copy()
        env.update(
            {
                "SOCIAL_MEDIA_COPILOT_BASE_URL": (
                    f"http://127.0.0.1:{cls.httpd.server_port}"
                ),
                "SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS": "*",
                "SOCIAL_MEDIA_COPILOT_API_TOKEN": "test-token",
            }
        )
        cls.proc = subprocess.Popen(
            [sys.executable, str(SERVER)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def rpc(self, method, params=None):
        request_id = getattr(self, "_request_id", 0) + 1
        self._request_id = request_id
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()
        response = json.loads(self.proc.stdout.readline())
        self.assertEqual(response["id"], request_id)
        return response

    def test_initialize_and_list_tools(self):
        initialized = self.rpc(
            "initialize",
            {"protocolVersion": "2025-03-26", "capabilities": {}},
        )
        self.assertEqual(
            initialized["result"]["serverInfo"]["name"],
            "social-media-copilot",
        )
        listed = self.rpc("tools/list")
        names = {tool["name"] for tool in listed["result"]["tools"]}
        self.assertEqual(
            names,
            {
                "social_media_health",
                "social_media_request",
                "social_media_set_cookies",
            },
        )

    def test_health_request_and_cookies(self):
        health = self.rpc(
            "tools/call",
            {"name": "social_media_health", "arguments": {}},
        )
        self.assertFalse(health["result"]["isError"])

        request = self.rpc(
            "tools/call",
            {
                "name": "social_media_request",
                "arguments": {
                    "url": "https://example.com/post/1",
                    "method": "GET",
                },
            },
        )
        self.assertTrue(request["result"]["structuredContent"]["ok"])

        cookies = self.rpc(
            "tools/call",
            {
                "name": "social_media_set_cookies",
                "arguments": {
                    "url": "https://example.com/",
                    "cookies": [{"name": "session", "value": "secret"}],
                },
            },
        )
        self.assertEqual(
            cookies["result"]["structuredContent"]["count"], 1
        )
        self.assertEqual(MockHandler.requests[-1][2], "Bearer test-token")

    def test_default_host_allowlist_blocks_unrelated_target(self):
        env = os.environ.copy()
        env["SOCIAL_MEDIA_COPILOT_BASE_URL"] = (
            f"http://127.0.0.1:{self.httpd.server_port}"
        )
        env.pop("SOCIAL_MEDIA_COPILOT_ALLOWED_HOSTS", None)
        payload = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "social_media_request",
                    "arguments": {"url": "https://example.com/"},
                },
            }
        ) + "\n"
        completed = subprocess.run(
            [sys.executable, str(SERVER)],
            input=payload,
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        response = json.loads(completed.stdout)
        self.assertTrue(response["result"]["isError"])
        self.assertIn("blocked", response["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
