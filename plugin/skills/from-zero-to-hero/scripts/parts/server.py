"""The study server: shows the pages of one course to the browser on this computer, and nobody else.

It listens on 127.0.0.1 only. A page from the internet that is open in the same browser cannot use it: the address (Host), the page that
asks (Origin) and the kind of the message are checked. It gives out only files of 6-site.
"""
import json
import os
import re
import socket
import sys
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import blocks, exam, gym
from .study import Study, Wrong

TYPES = {"html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8", "css": "text/css; charset=utf-8", "jpg": "image/jpeg", "woff2": "font/woff2"}
SAFE = r"(pages/)?[A-Za-z0-9][A-Za-z0-9.-]*\.(html|js|css|jpg|woff2)"
RULES = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
LARGEST = 100_000                                                           # bytes in one message


def actions(study):
    """What the pages can ask: {name: function with the values of the message}."""
    return {"state": lambda d: study.state(),
            "review": lambda d: study.round(),
            "gym": lambda d: gym.show(study, d),
            "activity": study.activity,
            "page": lambda d: study.page(d.get("class"), d.get("page"), d.get("seconds"), d.get("timing")),
            "answer": lambda d: study.answer(d.get("question"), d.get("given"), d.get("seconds"), d.get("place"), d.get("assisted"), d.get("timing")),
            "exam": lambda d: exam.start(study, d.get("key")),
            "exam-save": lambda d: exam.save(study, d),
            "exam-send": lambda d: exam.send(study, d),
            "exam-result": lambda d: exam.result(study, d.get("exam"), d.get("part")),
            "block": lambda d: blocks.change(study, d),
            "mark": lambda d: study.mark(d.get("id"), d.get("note", ""), d.get("page")),
            "settings": lambda d: study.change(**{k: d[k] for k in ("celebrate", "goal", "theme", "feeling") if k in d})}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, *args):
        pass

    def reply(self, code, body, kind="application/json; charset=utf-8"):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("Content-Security-Policy", RULES), ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Resource-Policy", "same-origin")):
            self.send_header(k, v)
        if code >= 400:
            self.close_connection = True
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def ours(self):
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts}) and self.headers.get("Sec-Fetch-Site") in (None, "same-origin", "none"):
            return True
        self.reply(403, {"error": "only for the pages of this course"})
        return False

    def do_GET(self):
        path = urlsplit(self.path).path
        if self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Host", "").rpartition(":")[0] in ("127.0.0.1", "localhost"):
            pass                                                            # a link to the course, for example from the chat, may open it
        elif not self.ours():
            return
        if path == "/who":
            return self.reply(200, {"app": "from-zero-to-hero", "folder": str(self.server.study.folder.resolve())} if self.headers.get("X-Mastery") else {})
        name = "index.html" if path == "/" else path[1:]
        full = self.server.study.folder / "6-site" / name
        if not re.fullmatch(SAFE, name) or ".." in name or not full.is_file():
            return self.reply(404, {"error": "not found"})
        self.reply(200, full.read_bytes(), TYPES[name.rpartition(".")[2]])

    do_HEAD = do_GET

    def do_POST(self):
        length = self.headers.get("Content-Length", "")
        size = int(length) if length.isascii() and length.isdigit() else 0
        body = self.rfile.read(min(size, 10 * LARGEST))                     # read it first: Windows cuts the answer off when something is left
        if not self.ours():
            return
        do = self.server.actions.get(urlsplit(self.path).path.removeprefix("/api/"))
        if not do or self.headers.get("Content-Type", "").split(";")[0] != "application/json" or not length or size > LARGEST:
            return self.reply(400, {"error": "not known"})
        try:
            d = json.loads(body or b"{}")
            if not isinstance(d, dict):
                raise ValueError
        except (ValueError, RecursionError):
            return self.reply(400, {"error": "not known"})
        try:
            self.reply(200, do(d))
        except Wrong as e:
            self.reply(400, {"error": str(e)})
        except OSError as e:                                                # the disk is full, or the file is locked: the page says that nothing was saved
            self.reply(500, {"error": f"not saved: {e.strerror or e}"})
        except Exception:                                                   # a mistake in this program: the page says that something is wrong, the window shows what
            self.reply(500, {"error": "not saved"})
            raise


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"                                   # Windows: with True, two programs could take the same port

    def __init__(self, study, port):
        super().__init__(("127.0.0.1", port), Handler)
        self.study, self.actions = study, actions(study)

    def handle_error(self, request, client_address):
        """The browser closed a page while it was loading: nothing is wrong. Everything else is shown."""
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)


def who(port):
    """The folder of the course that is served on this port, or None."""
    try:
        with socket.create_connection(("127.0.0.1", port), .3):
            pass
        ask = urllib.request.Request(f"http://127.0.0.1:{port}/who", headers={"X-Mastery": "1"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=2) as r:
            d = json.loads(r.read(2000))
        return d.get("folder") if d.get("app") == "from-zero-to-hero" else None
    except (OSError, ValueError, AttributeError):
        return None


def start(folder, port, study=None):
    """(server, address). server is None when this course is open already."""
    study = study or Study(folder)
    for p in range(port, port + 30):
        try:
            server = Server(study, p)
        except OSError:                                                     # somebody uses it: this course already, or another program
            if who(p) == str(study.folder.resolve()):
                return None, f"http://127.0.0.1:{p}/"
            continue
        return server, f"http://127.0.0.1:{p}/"
    raise OSError(f"no free port between {port} and {port + 29}")


def show(address):
    try:
        webbrowser.open(address)
    except Exception:                                                       # no browser is known here: the address stands in the window
        pass
