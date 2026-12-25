"""Optional local backend bridge for synthetic inputs."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

from .__main__ import LIMIT, run


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def reply(self, status, data):
        body = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path not in ("/v1/analyze", "/v2/advise", "/v2/review"):
            return self.reply(404, {"error": "unknown_route"})
        if (self.headers.get("Origin") is not None or
                self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"):
            return self.reply(403, {"error": "local_backend_only"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "json_required"})
        sizes = self.headers.get_all("Content-Length", [])
        if (len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit()
                or len(sizes[0]) > 9 or "Transfer-Encoding" in self.headers):
            return self.reply(400, {"error": "invalid_length"})
        size = int(sizes[0])
        if size > LIMIT:
            self.reply(413, {"error": "payload_too_large"})
            # Closing with unread bytes can reset the connection on Windows.
            # Discard a bounded prefix only, without parsing or delaying the reply.
            self.connection.settimeout(0.2)
            try:
                self.rfile.read(min(size, 2 * LIMIT))
            except OSError:
                pass
            return
        raw = self.rfile.read(size)
        if len(raw) != size:
            return self.reply(400, {"error": "truncated_body"})
        self.reply(*run(raw, self.path))


def local_server(port=8765):
    return HTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    with local_server() as server:
        print("POST http://127.0.0.1:8765  /v1/analyze  /v2/advise  /v2/review", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
