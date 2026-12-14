"""Run locally with Python 3.10+; no external dependencies."""
import argparse
import json
import logging
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from backend.app import dispatch
from backend.config import ROOT, MAX_BODY, database_path
from backend.repositories.sqlite_repository import SQLiteRepository
from backend.services.notification_service import NotificationService
from backend.services.scanner_service import ScannerService

ASSETS = {"/": "index.html", "/index.html": "index.html", "/style.css": "style.css", "/app.js": "app.js", "/config.js": "config.js", "/logo.svg": "logo.svg"}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"

def make_server(port=8080, db_path=None):
    service = ScannerService(SQLiteRepository(db_path or database_path()), NotificationService("local", True))
    class Handler(BaseHTTPRequestHandler):
        server_version = "PhishGuard"
        sys_version = ""
        def log_message(self, *args):
            pass
        def send_data(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)
        def json_response(self, status, data):
            self.send_data(status, json.dumps(data).encode(), "application/json; charset=utf-8")
        def route(self):
            p = self.server.server_port
            allowed = {f"127.0.0.1:{p}", f"localhost:{p}"}
            if self.headers.get("Host") not in allowed:
                self.json_response(400, {"ok":False,"error":"Invalid host."})
                return
            origin = self.headers.get("Origin")
            if origin and origin not in {"http://" + h for h in allowed}:
                self.json_response(403, {"ok":False,"error":"Cross-origin request denied."})
                return
            path = urlsplit(self.path).path
            if self.command == "GET" and path in ASSETS:
                asset = ROOT / "frontend" / ASSETS[path]
                data = asset.read_bytes()
                self.send_data(200, data, mimetypes.guess_type(asset)[0] or "application/octet-stream")
                return
            body = b""
            if self.command == "POST":
                if self.headers.get("Transfer-Encoding"):
                    self.json_response(400, {"ok":False,"error":"Transfer encoding not supported."})
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 0: raise ValueError()
                except ValueError:
                    self.json_response(400, {"ok":False,"error":"Invalid content length."})
                    return
                if length > MAX_BODY:
                    self.json_response(413, {"ok":False,"error":"Request is too large."})
                    return
                if self.headers.get_content_type() != "application/json":
                    self.json_response(400, {"ok":False,"error":"Expected application/json."})
                    return
                body = self.rfile.read(length)
            status, data = dispatch(self.command, path, body, service, "local", "local")
            self.json_response(status, data)
        do_GET = route
        do_POST = route
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return server

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        server = make_server(args.port)
    except OSError:
        if args.port != 8080: raise
        server = make_server(0)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"PhishGuard AI running at {url}", flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
