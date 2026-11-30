import io
import os
import re
import secrets
import threading
import time
import zipfile
from collections import deque
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import archive, auditor, docket, views
from .config import ROOT

workers = threading.BoundedSemaphore(2)
rate_lock = threading.Lock()
attempts = deque()

# The checkout also contains private state. Only these distribution files are served.
SOURCE_FILES = (
    ".gitignore", ".python-version", "README.md", "pyproject.toml", "uv.lock", "app.py",
    "alibi_auditor/__init__.py", "alibi_auditor/__main__.py", "alibi_auditor/config.py",
    "alibi_auditor/docket.py", "alibi_auditor/server.py", "alibi_auditor/views.py",
    "alibi_auditor/archive.py", "alibi_auditor/auditor.py", "tests/test_app.py",
    "alibi_auditor/templates/base.html", "alibi_auditor/templates/intake.html",
    "alibi_auditor/templates/case.html",
)


def source_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name in SOURCE_FILES:
            bundle.write(ROOT / name, f"alibi-auditor/{name}")
    return buffer.getvalue()


def reserve_attempt():
    with rate_lock:
        now = time.monotonic()
        while attempts and attempts[0] <= now - 3600:
            attempts.popleft()
        if len(attempts) >= 24:
            return False
        attempts.append(now)
        return True


class Handler(BaseHTTPRequestHandler):
    def browser_id(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            pass
        docket_cookie = cookies.get("docket")
        if docket_cookie and re.fullmatch(r"[0-9a-f]{48}", docket_cookie.value):
            return docket_cookie.value
        return secrets.token_hex(24)

    def cookie_header(self, owner):
        secure = "; Secure" if os.getenv("PUBLIC_APP") == "1" else ""
        self.send_header("Set-Cookie", f"docket={owner}; HttpOnly; SameSite=Strict; Path=/{secure}")

    def reply(self, data, owner, status=200, kind="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.cookie_header(owner)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        owner = self.browser_id()
        route = urlsplit(self.path).path
        if route == "/":
            return self.reply(views.intake(docket.history(owner)), owner)
        if route == "/source.zip":
            return self.reply(source_zip(), owner, kind="application/zip")
        if route == "/demo.mp4":
            self.send_response(302)
            self.send_header("Location", "https://drive.google.com/file/d/1trUs25hULElGa4G7jPz-BbJ4KMSxztTR/view")
            self.end_headers()
            return
        if route.startswith("/case/"):
            case = docket.lookup(owner, route[6:])
            if case:
                return self.reply(views.findings(case), owner)
        self.send_error(404)

    def do_POST(self):
        if self.path != "/audit":
            return self.send_error(404)
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send_error(400)
        if not 0 < size <= 9000:
            return self.send_error(400)
        fields = parse_qs(self.rfile.read(size).decode("utf-8", errors="replace"))
        excuse = fields.get("excuse", [""])[0].strip()
        if not 1 <= len(excuse) <= 600:
            return self.send_error(400)
        if not workers.acquire(blocking=False):
            return self.send_error(429, "Clerks are busy. Please try again shortly.")
        owner = self.browser_id()
        try:
            if not reserve_attempt():
                return self.send_error(429, "Hourly filing limit reached")
            cases = docket.history(owner)
            report = auditor.review(excuse, cases)
            reference = next((item for item in cases if item["id"] == report["match"]), None)
            case = dict(id="A-" + secrets.token_hex(4).upper(), excuse=excuse,
                        report=report, reference=reference)
            case["receipt"] = archive.file_case(case)
            docket.save(owner, case)
        except auditor.FreeCapacityError:
            return self.reply(views.page('<section class="sheet"><h2>Free model limit reached.</h2>'
                                         '<p>OpenRouter is limiting free requests. Try again after the quota resets.</p>'
                                         '<a href="/">Return to intake ↗</a></section>'), owner, 429)
        except auditor.AuditError:
            return self.reply(views.page('<section class="sheet"><h2>The clerk is offline.</h2>'
                                         '<p>OpenRouter could not complete this filing with a free model. Please try again shortly.</p>'
                                         '<a href="/">Return to intake ↗</a></section>'), owner, 503)
        finally:
            workers.release()
        self.send_response(303)
        self.send_header("Location", "/case/" + case["id"])
        self.cookie_header(owner)
        self.end_headers()


def main():
    docket.initialize()
    host = os.getenv("HOST", "0.0.0.0" if os.getenv("PUBLIC_APP") == "1" else "127.0.0.1")
    with ThreadingHTTPServer((host, int(os.getenv("PORT", "8080"))), Handler) as server:
        server.serve_forever()
