from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import mimetypes
import sqlite3
from datetime import datetime
import os


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db.sqlite3"
HOST = "127.0.0.1"
PORT = 8000
LOG_PATH = BASE_DIR / "server.log"


def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")
        handle.flush()
        os.fsync(handle.fileno())


def get_products():
    if not DB_PATH.exists():
        return []

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT name, price, image, description FROM products_product ORDER BY id"
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error:
        return []


def resolve_path(request_path):
    route_map = {
        "/": BASE_DIR / "portfolio.html",
        "/index.html": BASE_DIR / "portfolio.html",
        "/portfolio.html": BASE_DIR / "portfolio.html",
        "/shop": BASE_DIR / "index.html",
        "/collection.html": BASE_DIR / "templates" / "collection.html",
        "/contact.html": BASE_DIR / "contact.html",
        "/login.html": BASE_DIR / "login.html",
        "/address.html": BASE_DIR / "address.html",
        "/payment.html": BASE_DIR / "payment.html",
        "/summary.html": BASE_DIR / "summary.html",
        "/javascript.js": BASE_DIR / "javascript.js",
        "/collection.js": BASE_DIR / "collection.js",
        "/style.css": BASE_DIR / "style.css",
    }
    if request_path in route_map:
        return route_map[request_path]

    raw_path = unquote(request_path).lstrip("/")
    candidate = (BASE_DIR / raw_path).resolve()
    if BASE_DIR in candidate.parents or candidate == BASE_DIR:
        return candidate
    return None


class SheebmartHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="text/plain; charset=utf-8"):
        encoded = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/products":
            self._send(200, json.dumps(get_products()), "application/json; charset=utf-8")
            return

        file_path = resolve_path(path)
        if file_path and file_path.exists() and file_path.is_file():
            content_type, _ = mimetypes.guess_type(str(file_path))
            if not content_type:
                content_type = "application/octet-stream"
            self._send(200, file_path.read_bytes(), content_type)
            return

        self._send(404, "Not found")

    def log_message(self, format, *args):
        return


def main():
    log(f"starting on http://{HOST}:{PORT}")
    server = ThreadingHTTPServer((HOST, PORT), SheebmartHandler)
    log("server ready")
    print(f"Sheebmart running at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"fatal: {exc.__class__.__name__}: {exc}")
        raise
