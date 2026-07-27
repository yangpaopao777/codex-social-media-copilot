# Server Setup

## Contents

- Architecture
- Full Docker deployment
- Split deployment
- Health verification

## Architecture

The upstream `server` branch is not a standalone scraping API. Its HTTP Server forwards requests over Socket.IO to a Chrome extension worker. A healthy HTTP process without a connected worker cannot complete platform requests.

Upstream project: <https://github.com/iszhouhua/social-media-copilot/tree/server>

Supported platforms in the current branch are Xiaohongshu, Douyin, and Kuaishou.

## Full Docker Deployment

Use the upstream full image when Docker is available:

```bash
docker pull iszhouhua/social-media-copilot:latest
docker container run -d \
  --name social-media-copilot \
  --cap-add=SYS_ADMIN \
  -p 127.0.0.1:3000:3000 \
  iszhouhua/social-media-copilot:latest
```

Bind to `127.0.0.1` unless a TLS-authenticated reverse proxy protects the service.

## Split Deployment

For visible-browser operation or platform verification:

1. Clone the upstream `server` branch.
2. Install Node.js 18 or newer and pnpm.
3. Run `pnpm install` and start `server/`.
4. Build or run the extension from the repository root.
5. Load `output/chrome-mv3` as an unpacked extension in Chrome.
6. Open the extension side panel and connect it to the Server.

Chrome 137 and newer can restrict command-line `--load-extension` behavior in regular Chrome. For automated local workers, use an appropriate Chrome for Testing build or load the extension interactively.

## Health Verification

Prefer:

```bash
python3 scripts/check_setup.py
```

Expected response:

```json
{"status":"ok","connectedClients":1}
```

If `/health` is absent in an older upstream build, a successful `/` response only proves that HTTP is running; it does not prove a worker is connected.
