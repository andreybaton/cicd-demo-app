import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from src.calculator import add


def handle_request(raw_path: str):
    """Обрабатывает GET-запросы и возвращает (status_code, payload_dict)."""
    parsed = urlparse(raw_path)
    route = parsed.path

    if route == "/health":
        if os.getenv("SIMULATE_FAILURE") == "1":
            return 500, {"status": "error"}
        return 200, {"status": "ok"}

    if route == "/add":
        params = parse_qs(parsed.query)
        raw_a = params.get("a", [None])[0]
        raw_b = params.get("b", [None])[0]

        if raw_a is None or raw_b is None:
            return 400, {"error": "Parameters 'a' and 'b' are required"}

        try:
            a = float(raw_a) if "." in raw_a else int(raw_a)
            b = float(raw_b) if "." in raw_b else int(raw_b)
        except ValueError:
            return 400, {"error": "Parameters 'a' and 'b' must be valid numbers"}

        return 200, {"result": add(a, b)}

    return 404, {"error": "Not found"}


class CalculatorHTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        status_code, payload = handle_request(self.path)
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"[HTTP] {self.address_string()} - {format % args}", flush=True)


def run_server():
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer((host, port), CalculatorHTTPHandler)
    print(f"Starting HTTP server on {host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    run_server()
