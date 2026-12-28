"""Local-only price display. Start from the repo after building web/dist."""

import json
import time
from datetime import UTC, datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from subprocess import SubprocessError
from threading import Lock

from seaice import paths
from seaice.gas_spread import REPORT, collect, fetch

HOST = "127.0.0.1"
PORT = 8797
PATH = "/data/gas-spread.json"
PUBLIC = "https://arctic-sea-ice.career-kitchen.workers.dev"
lock = Lock()
cached = None
expires = 0.0


def local_report():
    global cached, expires
    with lock:
        if cached and time.monotonic() < expires:
            return cached
        r = json.loads(REPORT.read_text())
        try:
            latest = json.loads(fetch(PUBLIC + PATH))
            if latest["checked"] > r["checked"]:
                r = latest
        except (OSError, ValueError, KeyError, SubprocessError):
            pass
        now = datetime.now(UTC)
        try:
            pairs, quotes = collect(now.date())
            r["privateQuotes"] = quotes
            for d, v in pairs.items():
                r["series"].setdefault(d, v)
            r.update(checked=now.isoformat(), failed=False)
        except Exception:
            r["failed"] = True
        cached = json.dumps(r, allow_nan=False).encode()
        expires = time.monotonic() + (60 if r["failed"] else 900)
        return cached


class Local(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=paths.ROOT / "web/dist", **kwargs)

    def list_directory(self, path):
        self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{PORT}" or (
            self.path == PATH and self.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            self.send_error(403)
            return
        if self.path != PATH:
            return super().do_GET()
        body = local_report()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Local).serve_forever()
