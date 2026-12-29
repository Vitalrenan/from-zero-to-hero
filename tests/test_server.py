"""The study server, asked like a browser does, and like a bad page from the internet would."""
import http.client
import json
import os
import re
import subprocess
import sys
import threading
import unittest
from pathlib import Path

from study_help import HERE, WithCourse
from parts import server, site                                              # noqa: E402
from parts.files import Course                                              # noqa: E402

COMMAND = HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts/mastery.py"


class Server(WithCourse):
    def setUp(self):
        super().setUp()
        site.build(Course(self.folder))
        self.running, self.address = server.start(self.folder, 18770, self.study)
        threading.Thread(target=self.running.serve_forever, daemon=True).start()
        self.addCleanup(self.running.server_close)
        self.addCleanup(self.running.shutdown)
        self.port = self.running.server_port

    def ask(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            if body is not None and not isinstance(body, bytes):
                body = json.dumps(body).encode()
            c.request(method, path, body, {"Content-Type": "application/json", **{k.replace("_", "-"): v for k, v in headers.items()}} if method == "POST" else {k.replace("_", "-"): v for k, v in headers.items()})
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        finally:
            c.close()

    def test_a_class(self):
        for name in ("", "index.html", "journey.html", "review.html", "block.html", "M01-C01.html", "site.js", "site.css", "course.js", "text.woff2", "label.woff2"):
            code, body, head = self.ask("GET", "/" + name)
            self.assertEqual(code, 200, name)
            self.assertTrue(body)
            self.assertEqual(head["Cache-Control"], "no-store")
            self.assertIn("default-src 'self'", head["Content-Security-Policy"])
        self.assertEqual(self.ask("POST", "/api/page", {"class": "M01-C01", "page": 1, "seconds": 20})[:2], (200, b"{}"))
        code, body, _ = self.ask("POST", "/api/answer", {"question": "interest-e1", "given": self.study.c.questions["interest-e1"]["right"], "seconds": 9, "place": "class"})
        self.assertTrue(json.loads(body)["right"])
        self.assertEqual(self.text("history.jsonl").count("\n"), 2)
        self.assertEqual(json.loads(self.ask("POST", "/api/state", {})[1])["now"], "M01-C01")

    def test_a_focus_block(self):
        """Begin, stop, go on, end. The page reads the same from the server, and a message without a block does no harm."""
        say = lambda do, **d: json.loads(self.ask("POST", "/api/block", {"do": do, **d})[1])
        dash = lambda: json.loads(self.ask("POST", "/api/state", {})[1])["dash"]["block"]
        self.assertEqual([x["seconds"] for x in dash()["lengths"]], [300, 420, 720])
        self.assertEqual((say("go", id="nothing", active=20), say("last")), ({"open": None}, {}))
        b = say("start", seconds=420)["open"]
        self.assertEqual((b["planned"], b["active"]), (420, 0))
        page = {"id": b["id"], "tab": "page-1"}
        say("go", **page, seq=1, active=0)
        self.assertEqual(say("stop", **page, seq=2, active=61.5, why="blur", place={"class": "M01-C01", "page": 2})["open"]["active"], 61.5)
        self.assertEqual({k: dash()["open"][k] for k in ("id", "active", "place", "to")}, {"id": b["id"], "active": 61.5, "place": {"class": "M01-C01", "page": 2}, "to": "M01-C01"})
        self.assertEqual(say("end", **page, seq=3, active=425), {"open": None, "kept": True})
        x = say("last")
        self.assertEqual({k: x[k] for k in ("id", "planned", "active", "extra", "how", "rest")}, {"id": b["id"], "planned": 420, "active": 420, "extra": 5, "how": "done", "rest": 120})
        self.assertEqual((dash()["open"], dash()["last"], self.text("blocks.jsonl").count("\n"), self.text("open-block.json")), (None, 420, 1, ""))
        self.assertEqual(self.text("history.jsonl"), "", "a block sends no answer")

    def test_only_our_pages(self):
        for bad in ({"Host": "evil.example"}, {"Host": f"evil.example:{self.port}"}, {"Origin": "https://evil.example"}, {"Origin": "null"},
                    {"Sec_Fetch_Site": "cross-site"}, {"Sec_Fetch_Site": "same-site"}):
            self.assertEqual(self.ask("POST", "/api/state", {}, **bad)[0], 403, bad)
            self.assertEqual(self.ask("GET", "/course.js", **bad)[0], 403, bad)
        self.assertEqual(self.ask("POST", "/api/state", {}, Origin=f"http://127.0.0.1:{self.port}", Sec_Fetch_Site="same-origin")[0], 200)
        link = {"Sec_Fetch_Mode": "navigate", "Sec_Fetch_Site": "cross-site"}
        self.assertEqual(self.ask("GET", "/", **link)[0], 200, "a link in the chat opens the course")
        self.assertEqual(self.ask("GET", "/", Host="evil.example", **link)[0], 403)

    def test_only_files_of_the_site(self):
        for path in ("/../course.json", "/..%2fcourse.json", "/%2e%2e/course.json", "/pages/../../course.json", "/pages/..\\..\\course.json", "/progress/history.jsonl",
                     "/course.json", "/C:/Windows/win.ini", "/pages/", "/site.js/", "/nothing.html", "/site.css.", "/site.css::$DATA", "/%00.html"):
            self.assertEqual(self.ask("GET", path)[0], 404, path)

    def test_bad_messages(self):
        for body in (b"", b"[]"[:0]):
            self.assertEqual(self.ask("POST", "/api/state", body)[0], 200)
        for body in (b"[1]", b"{", b"\xff\xfe", b"[" * 50000, b"7"):
            self.assertEqual(self.ask("POST", "/api/state", body)[0], 400, body[:9])
        self.assertEqual(self.ask("POST", "/api/state", b" " * (server.LARGEST + 1))[0], 400)
        self.assertEqual(self.ask("POST", "/api/state", {}, Content_Type="text/plain")[0], 400, "a form of another page cannot send this")
        self.assertEqual(self.ask("POST", "/api/nothing", {})[0], 400)
        for d in ({}, {"question": ["x"]}, {"question": {"a": 1}, "place": "review"}, {"question": "interest-e1", "place": ["class"]}):
            self.assertEqual(self.ask("POST", "/api/answer", d)[0], 400, d)
        for d in ({}, {"class": ["M01-C01"], "page": 1}, {"class": "M01-C01", "page": 1.5}):
            self.assertEqual(self.ask("POST", "/api/page", d)[0], 400, d)
        for d in ({}, {"id": ["x"]}, {"id": {}}):
            self.assertEqual(self.ask("POST", "/api/mark", d)[0], 400, d)
        for d in ({}, {"do": "start"}, {"do": "start", "seconds": 600}, {"do": "start", "seconds": "420"}, {"do": ["start"]}, {"do": {}}):
            self.assertEqual(self.ask("POST", "/api/block", d)[0], 400, d)
        self.assertEqual(self.ask("POST", "/api/settings", {"feeling": [["a"], "good"], "goal": [1]})[0], 200)
        self.assertEqual(self.ask("POST", "/api/state", {})[0], 200, "it still works")
        self.assertEqual((self.text("history.jsonl"), self.text("open-block.json")), ("", ""))

    def test_not_saved(self):
        """The disk is full: the page must know it."""
        def full(*args):
            raise OSError(28, "No space left on device")
        self.study._add = full
        code, body, _ = self.ask("POST", "/api/page", {"class": "M01-C01", "page": 1, "seconds": 20})
        self.assertEqual(code, 500)
        self.assertIn("not saved", body.decode())

    def test_many_at_once(self):
        def one(n):
            self.ask("POST", "/api/page", {"class": "M01-C01", "page": 1 + n % 2, "seconds": 20})
        threads = [threading.Thread(target=one, args=(n,)) for n in range(24)]
        [t.start() for t in threads], [t.join() for t in threads]
        lines = self.text("history.jsonl").splitlines()
        self.assertEqual(len([json.loads(x) for x in lines]), 24)

    def test_open_already(self):
        self.assertEqual(server.start(self.folder, self.port), (None, f"http://127.0.0.1:{self.port}/"))
        other = self.home / "other"
        import shutil
        shutil.copytree(self.folder, other)
        two, address = server.start(other, self.port)
        try:
            self.assertGreater(two.server_port, self.port, "another course takes the next port")
        finally:
            two.server_close()


class Commands(WithCourse):
    def command(self, *args):
        return subprocess.run([sys.executable, str(COMMAND), *args], cwd=self.home, capture_output=True, text=True, encoding="utf-8", timeout=60, env={**os.environ, "PYTHONUTF8": "0"})

    def test_build_and_serve(self):
        done = self.command("build", "--course", self.NAME)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r"Built: M01, M02, M03\. 7 classes")
        self.assertIn("is not complete", self.command("build", "M07").stderr)
        p = subprocess.Popen([sys.executable, "-X", "utf8", str(COMMAND), "serve", str(self.folder) + os.sep + ".", "--no-browser", "--port", "18900"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        try:
            address = re.search(r"http://127\.0\.0\.1:(\d+)/", p.stdout.readline())
            self.assertTrue(address)
            self.assertEqual(server.who(int(address[1])), str(self.folder.resolve()))
            again = self.command("serve", self.NAME, "--no-browser", "--port", address[1])
            self.assertEqual((again.returncode, again.stdout), (0, f"The course is open already: {address[0]}\n"))
        finally:
            p.kill()
            p.communicate()

    def test_a_mistake_stops_the_build(self):
        path = self.folder / "5-questions/M01.txt"
        path.write_text(path.read_text("utf-8").replace("| easy |", "| eazy |", 1), "utf-8")
        done = self.command("build")
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("5-questions/M01.txt:", done.stdout)
        self.assertFalse((self.folder / "6-site/course.js").exists())

    def test_nothing_to_study(self):
        for p in (self.folder / "5-questions").glob("*.txt"):
            p.unlink()
        self.assertIn("nothing to study yet", self.command("serve", "--no-browser").stderr)


if __name__ == "__main__":
    unittest.main()
