"""Puts both apps behind one address, so paths can move to the new app one at a time."""

import tomllib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

HOP = {"connection", "keep-alive", "transfer-encoding", "content-encoding", "content-length", "host"}


def handler(old, new, moved, watch=None):
    client = httpx.Client(timeout=30, trust_env=False)

    class Front(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def forward(self):
            path = self.path.split("?")[0]
            base = new if any(path == m or (m.endswith("*") and path.startswith(m[:-1])) for m in moved) else old
            body = self.rfile.read(int(self.headers.get("content-length", 0)))
            headers = [(k, v) for k, v in self.headers.items() if k.lower() not in HOP]
            answer = client.request(self.command, base.rstrip("/") + self.path, content=body, headers=headers)
            self.send_response(answer.status_code)
            for key, value in answer.headers.multi_items():
                if key.lower() not in HOP:
                    self.send_header(key, value.removeprefix(base) if key.lower() == "location" else value)
            for key, value in watch(self.headers, self.command, self.path, body, answer) if watch else []:
                self.send_header(key, value)
            self.send_header("x-served-by", "new" if base == new else "old")
            self.send_header("content-length", str(len(answer.content)))
            self.end_headers()
            self.wfile.write(answer.content)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = forward

        def log_message(self, *_):
            pass

    return Front


def serve(config, port):
    data = tomllib.loads(Path(config).read_text(encoding="utf-8"))
    moved = data.get("moved", [])
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(data["old"]["url"], data["new"]["url"], moved))
    print(f"http://127.0.0.1:{port}  new app: {', '.join(moved) or 'nothing yet'}  old app: everything else")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
    return 0
