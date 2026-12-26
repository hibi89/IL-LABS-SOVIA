"""Optional local backend bridge for synthetic inputs."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from time import monotonic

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

    def body_size(self):
        sizes = self.headers.get_all("Content-Length", [])
        if (len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit()
                or len(sizes[0]) > 9 or "Transfer-Encoding" in self.headers):
            return None
        return int(sizes[0])

    def reject(self, status, reason):
        # Send first. Closing with unread request bytes can discard the
        # response on Windows. Never parse this body or dispatch it to ML.
        self.close_connection = True
        self.reply(status, {"error": reason})
        size = self.body_size()
        if not size:
            return
        remaining = min(size, 2 * LIMIT)
        deadline = monotonic() + 0.2
        try:
            while remaining:
                timeout = deadline - monotonic()
                if timeout <= 0:
                    break
                self.connection.settimeout(timeout)
                data = self.rfile.read1(min(remaining, 16384))
                if not data:
                    break
                remaining -= len(data)
        except OSError:
            pass

    def do_POST(self):
        if self.path not in ("/v1/analyze", "/v2/advise", "/v2/review"):
            return self.reject(404, "unknown_route")
        if (self.headers.get("Origin") is not None or
                self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"):
            return self.reject(403, "local_backend_only")
        if self.headers.get_content_type() != "application/json":
            return self.reject(415, "json_required")
        size = self.body_size()
        if size is None:
            return self.reject(400, "invalid_length")
        if size > LIMIT:
            return self.reject(413, "payload_too_large")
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
