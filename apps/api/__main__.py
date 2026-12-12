"""Local server: CARBON_SENSE_API_TOKENS=dev python -m apps.api [port]"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from apps.api import handle


class Handler(BaseHTTPRequestHandler):
    def _serve(self):
        url = urlsplit(self.path)
        n = min(int(self.headers.get("content-length") or 0), 70000)
        status, body = handle(self.command, url.path, dict(parse_qsl(url.query)), dict(self.headers), self.rfile.read(n) if n else b"")
        data = b"" if body is None else json.dumps(body, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _serve

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8010
    print(f"http://127.0.0.1:{port}/v1/zones")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
