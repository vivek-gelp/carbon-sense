"""Hosted entry (Vercel Python function). All routing lives in apps/api; this file only adapts the request.
Not deployed yet: hosting is not chosen. `vercel.json` sends /v1/* and /mcp here."""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # the function does not get the repo root on its path

from apps.api import handle  # noqa: E402


class handler(BaseHTTPRequestHandler):  # noqa: N801  the name the host looks for
    def _serve(self):
        url = urlsplit(self.path)
        q = dict(parse_qsl(url.query))
        path = q.pop("__path", url.path)
        n = min(int(self.headers.get("content-length") or 0), 70000)
        status, body = handle(self.command, path, q, dict(self.headers), self.rfile.read(n) if n else b"")
        data = b"" if body is None else json.dumps(body, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _serve
