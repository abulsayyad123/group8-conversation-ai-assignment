"""A loopback HTML form. Every action goes through the same service as the CLI."""
import re
import secrets
import sqlite3
from html import escape
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit


HERE = Path(__file__).parent
TEMPLATE = Template((HERE / "page.html").read_text(encoding="utf-8"))
CSS = (HERE / "style.css").read_bytes()
PHASES = {"collecting": "Collecting details", "choose_pickup": "Choose a pickup desk",
          "refill_preview": "Confirm refill request", "review_preview": "Confirm review case",
          "submitted": "Refill request logged", "in_review": "Flagged for review", "duplicate": "Case already open"}


def render(view):
    state = view["state"]
    phase = state["phase"]
    entries = view["history"]
    # Put the new reply first so a page reload always shows the latest action.
    history = "".join(f"<article><h3>{escape(turn['action'])}</h3><p>{escape(turn['reply'])}</p></article>"
                      for turn in reversed(entries))
    if not history:
        history = "<p>" + escape(view["summary"]) + "</p>"
    if phase in ("submitted", "in_review", "duplicate"):
        buttons = ["Status", "New request"]
    elif phase in ("refill_preview", "review_preview"):
        buttons = ["Confirm", "Central", "Riverside", "Discard draft"]
    elif phase == "choose_pickup":
        buttons = ["Central", "Riverside", "Keep this pickup", "Discard draft"]
    elif not state["rx"]:
        buttons = ["RX-1001", "RX-1002", "RX-1003"]
    else:
        buttons = ["Central", "Riverside"]
    shortcuts = "".join(f'<button name="message" value="{escape(item)}">{escape(item)}</button>' for item in buttons)
    details = "".join(f"<div><dt>{key}</dt><dd>{escape(value or '—')}</dd></div>"
                      for key, value in (("Mock ID", state["rx"]), ("Pickup", state["pickup"]), ("Reference", state["reference"])))
    return TEMPLATE.substitute(history=history, shortcuts=shortcuts, details=details, phase=PHASES[phase]).encode()


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body=b"", mime="text/plain; charset=utf-8", cookie=None, location=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"refilldesk={cookie}; Path=/; HttpOnly; SameSite=Strict")
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        item = jar.get("refilldesk")
        return item.value if item and re.fullmatch("[a-f0-9]{32}", item.value) else None

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/style.css":
            return self.send_body(200, CSS, "text/css; charset=utf-8")
        if path != "/":
            return self.send_body(404, b"Unknown page.")
        known = self.session()
        session = known or secrets.token_hex(16)
        try:
            page = render(self.server.desk.view(session))
        except sqlite3.OperationalError:
            return self.send_body(503, b"The local database is unavailable. Try again.")
        self.send_body(200, page, "text/html; charset=utf-8", cookie=None if known else session)

    def do_POST(self):
        if urlsplit(self.path).path != "/message":
            return self.send_body(404, b"Unknown endpoint.")
        session = self.session()
        if not session:
            return self.send_body(400, b"Open the home page to start a session.")
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return self.send_body(415, b"Send a form message.")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("The form is empty or too large.")
            form = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True, max_num_fields=4)
            fields = form.get("message", [])
            if len(fields) != 1:
                raise ValueError("Send one message per turn.")
            self.server.desk.turn(session, fields[0])
        except (UnicodeDecodeError, ValueError) as exc:
            return self.send_body(HTTPStatus.BAD_REQUEST, str(exc).encode())
        except sqlite3.OperationalError:
            return self.send_body(503, b"The local database is unavailable. Try again.")
        self.send_body(HTTPStatus.SEE_OTHER, location="/")


def create_server(desk, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.desk = desk
    return server
