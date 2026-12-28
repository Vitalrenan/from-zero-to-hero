"""PowerPoint files and old Office files. The tests with the real programs run only when nobody uses these programs now."""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts"), str(HERE)]
import small                                                                # noqa: E402
from parts import extract, office, sources                                  # noqa: E402
from parts.setup import office as programs, package                         # noqa: E402

OLD, HEART = HERE / "office", HERE / "courses" / "el-corazon" / "1-sources"
SAME = {"datas.doc": HERE / "courses/independencia-do-brasil/1-sources/datas.docx", "savings.xls": HERE / "courses/money-basics/1-sources/savings.xlsx"}


def running():
    """{process} of the three programs."""
    if os.name != "nt":
        return set()
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace", **office.HIDDEN).stdout
    return {line.split('","')[1] for line in out.splitlines() if line.split('"')[1:2] and line.split('"')[1] in office.EXE.values()}


def why_not():
    if len(programs()) < 3 or not package("pywin32") or not package("pypdfium2") or not package("openpyxl"):
        return "Microsoft Office or a package is not on this computer"
    return "an Office program is open: these tests must not touch the files of a person" if running() else ""


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="mastery-test-"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        (self.folder / "1-sources").mkdir()
        (self.folder / "course.json").write_text('{"format": 1, "name": "x"}', "utf-8")

    def add(self, *paths):
        for p in paths:
            shutil.copy(p, self.folder / "1-sources")

    def run_it(self):
        out, code = extract.run(self.folder)
        return "\n".join(out), code

    def report(self):
        return (self.folder / "2-raw-content" / "report.md").read_text("utf-8")


def read(path):
    return [(p["title"], p["lines"]) for p in sources.READ[path.suffix](path)["pages"]]


class Locked(Folder):
    """A file with a password is found without any program."""

    def test_who_needs_a_password(self):
        files = {p.name: office.locked(p) for p in [*OLD.iterdir(), HEART / "pulso.ppt", HEART / "corazon.pptx"]}
        self.assertEqual({k for k, v in files.items() if v}, {"locked.doc", "locked.ppt", "locked.xls"})
        self.assertEqual(len(files), 8)

    def test_damaged_files(self):
        rnd = random.Random(1)
        for source in OLD.iterdir():
            good = source.read_bytes()
            path = self.folder / source.name
            for _ in range(20):
                data = bytearray(good[:rnd.choice((0, 3, 511, 512, 513, 530, 5000, len(good)))])
                for _ in range(min(len(data), 30)):
                    data[rnd.randrange(min(len(data), 1200))] = rnd.randrange(256)
                path.write_bytes(data)
                self.assertIn(office.locked(path), (True, False))

    def test_the_student_gets_the_reason(self):
        self.add(OLD / "locked.doc", OLD / "locked.ppt", OLD / "locked.xls")
        with mock.patch.object(office, "convert", side_effect=AssertionError("no program must start")):
            out, code = self.run_it()
        self.assertEqual(code, 1)
        for n, name in enumerate(("locked.doc", "locked.ppt", "locked.xls"), 1):
            self.assertIn(f"S0{n} | {name} | ask: it has a password. Please send it without the password", self.report())

    def test_no_program(self):
        self.add(OLD / "datas.doc")
        with mock.patch.object(office, "can", return_value=False), mock.patch("parts.setup.office", return_value=[]), mock.patch("parts.setup.libreoffice", return_value=None):
            out, code = self.run_it()
        self.assertEqual(code, 1)
        self.assertIn("S01 | datas.doc | ask: ", self.report())
        self.assertIn("Please save it as PDF", self.report())


class Libre(Folder):
    """The way over LibreOffice, with a small program that acts like it: it copies a ready file to the place that it was told."""

    def program(self, text):
        script = self.folder / "fake.py"
        script.write_text("import pathlib, shutil, sys, time\na = sys.argv\nto, out, source = a[a.index('--convert-to') + 1], pathlib.Path(a[a.index('--outdir') + 1]), pathlib.Path(a[-1])\n"
                          "assert source.exists()\nout.mkdir(exist_ok=True)\n" + text, "utf-8")
        if os.name == "nt":
            start = self.folder / "soffice.cmd"
            start.write_text(f'@"{sys.executable}" "{script}" %*\n', "utf-8")
        else:
            start = self.folder / "soffice"
            start.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', "utf-8")
            start.chmod(0o755)
        return mock.patch("parts.setup.libreoffice", return_value=str(start)), mock.patch("parts.setup.office", return_value=[])

    def test_an_old_file(self):
        self.add(OLD / "datas.doc")
        a, b = self.program(f"if to == 'docx': shutil.copy(r'{SAME['datas.doc']}', out / (source.stem + '.docx'))\n")
        with a, b:
            self.assertTrue(office.can(".doc"))
            out, code = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("S01 | datas.doc | 2 parts | pt-BR", self.report())

    def test_nothing_comes_out(self):
        self.add(OLD / "datas.doc")
        a, b = self.program("sys.exit(1)")
        with a, b:
            self.assertEqual(self.run_it()[1], 1)
        self.assertIn("LibreOffice could not open it. Please save it as PDF", self.report())

    def test_it_takes_too_long(self):
        self.add(OLD / "datas.doc")
        a, b = self.program("time.sleep(60)")
        start = time.time()
        with a, b, mock.patch.object(office, "LIMIT", 1):
            self.assertEqual(self.run_it()[1], 1)
        self.assertLess(time.time() - start, 20)


class Stuck(Folder):
    """A program that never answers, for example because it waits for a password. It is stopped, and the next file is still read."""
    CHILD = """import json, shutil, subprocess, sys, time
jobs = json.load(sys.stdin)
program = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
open(HERE + "/started.txt", "a").write(f"{program.pid} ")
print(json.dumps({"mine": [program.pid]}), flush=True)
for n, (copy, want) in enumerate(jobs):
    if copy.endswith("0.doc"):
        STUCK
    shutil.copy(NEW, want[".docx"])
    print(json.dumps({"n": n}), flush=True)
program.kill()
"""

    def alive(self, pid):
        if os.name == "nt":
            return pid in subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, errors="replace", **office.HIDDEN).stdout
        try:
            os.kill(int(pid), 0)
        except ProcessLookupError:
            return False
        return True

    def test_two_files(self):
        self.add(OLD / "datas.doc")
        shutil.copy(OLD / "datas.doc", self.folder / "1-sources" / "a.doc")
        with open(self.folder / "1-sources" / "a.doc", "ab") as f:
            f.write(b" ")
        for what, reason in (("time.sleep(60)", "the program took too long. It may be waiting for a password"), ("sys.exit(1)", "the program closed itself")):
            with self.subTest(what=what):
                shutil.rmtree(self.folder / "2-raw-content", ignore_errors=True)
                script, start = self.folder / "child.py", time.time()
                script.write_text(self.CHILD.replace("STUCK", what).replace("HERE", repr(str(self.folder))).replace("NEW", repr(str(SAME["datas.doc"]))), "utf-8")
                with mock.patch.object(office, "CHILD", str(script)), mock.patch.object(office, "LIMIT", 4), mock.patch("parts.setup.office", return_value=["Word"]), \
                        mock.patch("parts.setup.package", return_value="1"):
                    out, code = self.run_it()
                self.assertEqual(code, 1)
                self.assertIn(f"S01 | a.doc | ask: {reason}. Please save it as PDF", self.report())
                self.assertIn("S02 | datas.doc | 2 parts | pt-BR", self.report())
                self.assertLess(time.time() - start, 25)
        started = (self.folder / "started.txt").read_text().split()
        self.assertEqual(len(started), 4)
        self.assertEqual([pid for pid in started if self.alive(pid)], [])


@unittest.skipIf(why_not(), why_not())
class Office(Folder):
    def setUp(self):
        super().setUp()
        self.before = running()

    def closed(self):
        """PowerPoint needs a few seconds to go."""
        for _ in range(40):
            if running() <= self.before:
                return True
            time.sleep(.5)
        return False

    def test_every_type(self):
        """The old types give the same words as the new ones. PowerPoint shows a hidden slide, too."""
        self.assertEqual(dict(office.convert([])), {})
        self.add(OLD / "datas.doc", OLD / "savings.xls", OLD / "hidden.pptx", HEART / "pulso.ppt")
        made = {}
        jobs = {p.name: p for p in (self.folder / "1-sources").iterdir()}
        for path, result in office.convert([(jobs["datas.doc"], [".docx", ".pdf"]), (jobs["savings.xls"], [".xlsx"]), (jobs["pulso.ppt"], [".pptx", ".pdf"]), (jobs["hidden.pptx"], [".pdf"])]):
            self.assertIsInstance(result, dict, result)
            made[path.name] = {t: read(p) for t, p in result.items() if t != ".pdf"} | {"pdf": (".pdf" in result and len(sources.pdf(result[".pdf"])["pages"]))}
        self.assertEqual(made["datas.doc"][".docx"], read(SAME["datas.doc"]))
        self.assertEqual(made["savings.xls"][".xlsx"], read(SAME["savings.xls"]))
        self.assertEqual((made["pulso.ppt"]["pdf"], len(made["pulso.ppt"][".pptx"]), made["hidden.pptx"]["pdf"]), (3, 3, 3))

        for name in ("datas.doc", "savings.xls", "pulso.ppt"):              # again at once: PowerPoint is still closing itself
            jobs[name].unlink()
        out, code = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("S01-p1 | text \u2714\nS01-p2 | text \u2714 | picture: later\nS01-p3 | text \u2714 | picture: later", self.report())
        self.assertIn("(hidden slide)", (self.folder / "2-raw-content" / "S01-part-01.md").read_text("utf-8"))
        self.assertIn("look-S01-p2+p3.jpg", out)
        self.assertTrue(self.closed(), "a program is still open")

    def test_the_open_program_of_the_student(self):
        """There is only one PowerPoint on a computer. When it was open before, it stays open, with its file."""
        import win32com.client
        mine = win32com.client.DispatchEx("PowerPoint.Application")
        try:
            shown = mine.Presentations.Open(str(HEART / "pulso.ppt"), True, False, False)
            self.add(HEART / "pulso.ppt")
            out, code = self.run_it()
            self.assertEqual(code, 0, out)
            self.assertEqual((mine.Presentations.Count, shown.Slides.Count), (1, 3))
            shown.Close()
        finally:
            mine.Quit()
        del mine, shown
        self.assertTrue(self.closed(), "a program is still open")


if __name__ == "__main__":
    unittest.main()
