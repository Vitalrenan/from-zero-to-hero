"""A copy of a sample course, a clock that the test sets, and a student who knows the solutions."""
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts"))
from parts.study import Study                                               # noqa: E402

FIRST = datetime(2027, 1, 4, 19, 0)


class Clock:
    def __init__(self, at=FIRST):
        self.at = at

    def __call__(self):
        self.at += timedelta(seconds=1)
        return self.at


def given(q, right=True, wrong=None):
    """What the page sends for a right or a wrong answer."""
    if q["type"] in ("word", "number"):
        return q["answers"][0] if right else "x9"
    if q["type"] == "pairs":
        some = [list(p) for p in q["pairs"]]
        return some if right else [[a, some[i - 1][1]] for i, (a, _) in enumerate(some)]
    if q["type"] == "order":
        return q["order"] if right else q["order"][::-1]
    return q["right"] if right else ([q["right"][0]] if q["type"] == "two" else []) + [wrong or q["wrong"][0]["text"]]


class WithCourse(unittest.TestCase):
    NAME, PROGRESS = "money-basics", False

    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="mastery-test-"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.folder = self.home / self.NAME
        shutil.copytree(HERE / "courses" / self.NAME, self.folder)
        if not self.PROGRESS:
            shutil.rmtree(self.folder / "progress")
        self.clock = Clock()
        self.study = Study(self.folder, self.clock)

    def day(self, n, hour=19):
        self.clock.at = FIRST.replace(hour=hour) + timedelta(days=n)

    def text(self, name):
        path = self.folder / "progress" / name
        return path.read_text("utf-8") if path.exists() else ""

    def read(self, cid):
        """Reads all pages of a class at a normal speed."""
        for n in range(1, sum(len(ch["topics"]) for ch in self.study.c.classes[cid]["chapters"]) + 1):
            self.study.page(cid, n, 24)

    def answer(self, qid, right=True, place="review", seconds=25, wrong=None):
        return self.study.answer(qid, given(self.study.c.questions[qid], right, wrong), seconds, place)

    def do_review(self, wrong=()):
        """Answers everything of today. `wrong` = KTs that go wrong."""
        done = []
        while some := self.study.round()["questions"]:
            for q in some:
                k = q["id"].rsplit("-", 1)[0]
                self.answer(q["id"], k not in wrong)
                done.append(q["id"])
        return done
