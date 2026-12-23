"""Launch the local VoxDesk web application. Python 3.10+ standard library only."""
from __future__ import annotations

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import sqlite3
import sys
import threading
import webbrowser

from assistant import Assistant
from commands import Invalid
from desktop import Listener, WINDOWS
from targets import INDEX

BASE = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/mark.svg": ("mark.svg", "image/svg+xml")}


class LocalApp(ThreadingHTTPServer):
    def __init__(self, database, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = f"http://{self.host}"
        self.nonce = secrets.token_urlsafe(32)
        self.assistant = Assistant(database)
        self.mic = Listener()

    def server_close(self):
        self.mic.stop()
        super().server_close()
        with self.assistant.lock:
            self.assistant.db.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Commands, transcripts and notes stay out of terminal logs.
        pass

    def respond(self, body, code=200, mime="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; "
                         "frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in ASSETS:
            return self.respond({"error": "Not found."}, 404)
        asset, mime = ASSETS[self.path]
        content = (BASE / asset).read_bytes()
        if self.path == "/":
            content = content.replace(b"__SESSION__", self.server.nonce.encode())
        self.respond(content, mime=mime)

    def do_POST(self):
        if (self.path != "/api" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != self.server.origin
                or self.headers.get("X-VoxDesk") != self.server.nonce
                or self.headers.get_content_type() != "application/json"):
            return self.respond({"error": "Reload VoxDesk in its original tab."}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 32768:
                return self.respond({"error": "Request too large or empty."}, 413)
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError
            # Reject unpaired Unicode surrogates before reaching the database.
            json.dumps(data, ensure_ascii=False).encode()
        except (ValueError, RecursionError):
            return self.respond({"error": "Invalid request."}, 400)
        try:
            if data.get("op") in ("listen", "stop-listening", "listen-status"):
                session = data.get("session")
                if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9-]{8,64}", session):
                    raise Invalid("Invalid microphone session.")
                if data["op"] == "stop-listening":
                    self.server.mic.stop(session)
                    result = {}
                elif data["op"] == "listen-status":
                    result = {"ready": self.server.mic.status(session)}
                else:
                    language = data.get("language", "en-IN")
                    if language not in ("en-IN", "en-US", "en-GB"):
                        raise Invalid("Select an English language in Settings.")
                    hints = self.server.assistant.vocabulary(data.get("confirming") is True)
                    result = self.server.mic.listen(session, language, hints)
            else:
                result = self.server.assistant.request(data)
        except Invalid as exc:
            result = {"error": str(exc)}
        except sqlite3.Error:
            return self.respond({"error": "Couldn’t access your local data. Check disk space and permissions."}, 500)
        self.respond(result)


def main():
    parser = argparse.ArgumentParser(description="VoxDesk local voice assistant")
    parser.add_argument("--no-browser", action="store_true", help="Only print the local URL")
    parser.add_argument("--port", type=int, default=0, help="Choose a fixed port instead of a free port")
    parser.add_argument("--temporary", action="store_true", help="Keep the database in memory for a demo")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Port must be between 0 and 65535.")
    try:
        database = ":memory:"
        if not args.temporary:
            home = Path.home() / ".voxdesk"
            home.mkdir(exist_ok=True, mode=0o700)
            database = home / "voxdesk.sqlite3"
        with LocalApp(database, args.port) as server:
            print("VoxDesk |", server.origin, "\nLeave this terminal open. Press Ctrl+C to quit.", flush=True)
            if WINDOWS:
                threading.Thread(target=INDEX.read, daemon=True).start()
            if not args.no_browser:
                threading.Timer(.3, webbrowser.open, args=(server.origin,)).start()
            server.serve_forever()
    except KeyboardInterrupt:
        print("\nVoxDesk stopped.")
    except (OSError, sqlite3.Error) as exc:
        sys.exit(f"Could not start VoxDesk: {exc}")


if __name__ == "__main__":
    main()
