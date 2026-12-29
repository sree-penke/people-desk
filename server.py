"""A loopback-only HTTP interface for the local learning project."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from agent import EXAMPLES, FIELDS, QuestionError, ask

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/illustration.svg": ("illustration.svg", "image/svg+xml"),
}


class Handler(BaseHTTPRequestHandler):
    def send_body(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def respond(self, data, status=200):
        self.send_body(json.dumps(data).encode(), "application/json", status)

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        if not self.valid_host():
            return self.respond({"error": "Local connections only."}, 403)
        if self.path in ASSETS:
            filename, mime = ASSETS[self.path]
            return self.send_body((WEB / filename).read_bytes(), mime)
        if self.path == "/api/employees":
            try:
                rows = self.server.store.read(f"SELECT {FIELDS} FROM employees ORDER BY name")
                return self.respond({"employees": rows, "examples": EXAMPLES})
            except SQLAlchemyError:
                return self.respond({"error": "Could not read the employees table."}, 500)
        self.respond({"error": "Page not found."}, 404)

    def do_POST(self):
        if not self.valid_host():
            return self.respond({"error": "Local connections only."}, 403)
        if self.path != "/api/ask":
            return self.respond({"error": "Page not found."}, 404)
        if self.headers.get_content_type() != "application/json":
            return self.respond({"error": "Expected JSON."}, 415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError
            result = ask(self.server.store, data.get("question"))
        except QuestionError as exc:
            return self.respond({"error": str(exc)}, 400)
        except (ValueError, RecursionError):
            return self.respond({"error": "Invalid question request."}, 400)
        except SQLAlchemyError:
            return self.respond({"error": "Could not query the employee database."}, 500)
        self.respond(result)


def serve(store, port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.store = store
        print(f"Open http://127.0.0.1:{server.server_port}/  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
