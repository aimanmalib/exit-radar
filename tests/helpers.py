"""Shared test helpers: fixture paths, an in-process CLI runner and a local HTTP server standing in for CMC + Aktuari."""

import io
import json
import shutil
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from exit_radar.__main__ import main

FIX = Path(__file__).resolve().parent / "fixtures" / "run"
KEY = "test-key-0123456789abcdef-not-real"


def run_cli(argv, environ):
    out, err = io.StringIO(), io.StringIO()
    rc = main(argv, environ=environ, stdout=out, stderr=err)
    return rc, out.getvalue(), err.getvalue()


def page_html():
    cd = (FIX / "aktuari" / "client-data.json").read_text(encoding="utf-8")
    return ('<!doctype html><html><body><h1>Assets</h1>'
            f'<script type="application/json" class="client-data">{cd}</script></body></html>').encode("utf-8")


class Fake:
    """Local server: /v1/cryptocurrency/listings/latest, /aset/, /indeks/hayat/<b>.json. Records every request."""

    def __init__(self):
        self.requests = []
        self.cmc_status = 200
        self.cmc_body = (FIX / "listings.json").read_bytes()
        self.page_status = 200
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                fake.requests.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}})
                path = self.path.split("?")[0]
                if path == "/v1/cryptocurrency/listings/latest":
                    code, body = fake.cmc_status, fake.cmc_body
                elif path == "/aset/":
                    code, body = fake.page_status, page_html()
                elif path.startswith("/indeks/hayat/"):
                    f = FIX / "aktuari" / "hayat" / path.rsplit("/", 1)[1]
                    code, body = (200, f.read_bytes()) if f.exists() else (404, b"not found")
                else:
                    code, body = 404, b"not found"
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *a):
        self.server.shutdown()
        self.server.server_close()

    def cmc_error(self, code, message):
        self.cmc_status = code
        self.cmc_body = json.dumps({"status": {"timestamp": "2026-12-09T12:00:00.000Z", "error_code": 1002 if code == 401 else 1008,
                                               "error_message": message, "elapsed": 0, "credit_count": 0}}).encode("utf-8")

    def paths(self, prefix):
        return [r for r in self.requests if r["path"].startswith(prefix)]


class TempDirCase:
    """Mixin: self.tmp (Path) cleaned after each test; self.env() = environment pointing state/cache/out into it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="exit-radar-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def env(self, **extra):
        e = {"EXIT_RADAR_CACHE": str(self.tmp / "cache"), "EXIT_RADAR_STATE": str(self.tmp / "state"),
             "EXIT_RADAR_OUT": str(self.tmp / "out")}
        e.update(extra)
        return e
