"""A tiny web server for the Trust Console. Built-in Python only, nothing to install.

Run it:   python -m trust_console.server
Open:     http://127.0.0.1:8000

It listens on your own computer only (127.0.0.1), so nobody else can reach it.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .engine import run
from .scenarios import SCENARIOS

HOST, PORT = "127.0.0.1", 8000
PAGE = Path(__file__).with_name("index.html")


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/api/scenarios":
            self.send_json(200, SCENARIOS)
        elif self.path in ("/", "/index.html") and PAGE.exists():
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self.send_json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(size))
            outcome = run(
                str(body.get("message", "")),
                str(body.get("customer_id", "")),
                [
                    {k: str(lead.get(k, "")) for k in ("company", "email", "notes")}
                    for lead in body.get("leads", [])
                ],
                "yes" if body.get("manager_says") == "yes" else "no",
            )
        except (ValueError, TypeError, AttributeError):
            self.send_json(400, {"error": "bad request"})
            return
        self.send_json(200, outcome)

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Trust Console running at http://{HOST}:{PORT}  (press Ctrl+C to stop)")
    HTTPServer((HOST, PORT), Handler).serve_forever()
