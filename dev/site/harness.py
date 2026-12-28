"""Study servers for the browser tests: copies of the 3 sample courses, each one with the story of make_history.py and once without any progress.

python dev/site/harness.py   prints one line with JSON: {"en": address, "en-new": address, …}. It stops when its input is closed.
More than the real server: /api/clock {"at": "2027-01-03T19:00:00"} sets the time, /api/engine gives what the engine says about history.jsonl.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "plugin/skills/from-zero-to-hero"
sys.path.insert(0, str(SKILL / "scripts"))
from parts import engine, server, site                                      # noqa: E402
from parts.files import Course, read_history                                # noqa: E402
from parts.graph import active                                              # noqa: E402
from parts.study import Study                                               # noqa: E402

COURSES = {"en": "money-basics", "es": "el-corazon", "pt-BR": "independencia-do-brasil"}
COURSES = {k: REPO / "tests" / "courses" / v for k, v in COURSES.items()}
OWN = {k: Path(v) for k, v in json.loads(os.environ.get("MASTERY_COURSES", "{}")).items()}     # {"en": folder}: a student studies this course instead


class Clock:
    def __init__(self, at):
        self.set(at)

    def set(self, at):
        self.at, self.real = datetime.fromisoformat(at), datetime.now()

    def __call__(self):
        return self.at + (datetime.now() - self.real)


def run(folder, at):
    if folder.name.startswith("money"):                                     # one course with an exam guide: the mock exam
        (folder / "5-questions/guide.txt").write_text("# Exam guide | S01-p1\nquestions: 20\nminutes: 30\npass: 70%\n45% | Interest | M01\n30% | Loans | M02\n25% | Saving | M03\n", "utf-8")
    c = Course(folder)
    if site.stale(c):
        site.build(c)
    clock = Clock(at)
    study = Study(folder, clock)
    running, address = server.start(folder, 8900, study)

    def set_clock(d):
        clock.set(d["at"])
        return {}

    def ask_engine(d):
        """Calculated from the saved file only, without the server."""
        c = Course(folder)
        history = read_history(Path(folder) / "progress" / "history.jsonl", [])
        today = engine.study_day(clock().isoformat())
        m = engine.mastery(engine.replay(history), list(active(c)), today, study.exam_day)
        week = sum(e["seconds"] for e in history if today - 7 < engine.study_day(e["at"]) <= today)
        ready = None
        if c.guide:                                                         # by hand: .45 * M01 + .3 * M02 + .25 * M03
            mean = lambda k: (lambda some: sum(some) / len(some))([x["recall"] for i, x in m["kts"].items() if c.kts[i]["home"].startswith(k)])
            ready = .45 * mean("M01") + .3 * mean("M02") + .25 * mean("M03")
        return {"lines": len(history), "minutes": round(week / 60), "ready": ready, **m,
                "saved": json.loads((Path(folder) / "progress" / "mastery.json").read_text("utf-8")),
                "solutions": {q["id"]: {"type": q["type"], "right": q["right"], "pairs": q["pairs"], "order": q["order"], "answers": q["answers"],
                                        "wrong": [w["text"] for w in q["wrong"]]} for q in c.questions.values()}}

    running.actions |= {"clock": set_clock, "engine": ask_engine}
    threading.Thread(target=running.serve_forever, daemon=True).start()
    return address


if __name__ == "__main__":
    home = Path(tempfile.mkdtemp(prefix="mastery-site-"))
    try:
        out = {}
        for lang, source in (OWN or COURSES).items():
            for kind in ("-new",) if OWN else ("", "-new"):
                to = home / (source.name + kind)
                shutil.copytree(source, to)
                if kind:
                    shutil.rmtree(to / "progress", ignore_errors=True)
                out[lang + kind] = run(to, "2026-12-28T19:00:00")
        print(json.dumps(out), flush=True)
        sys.stdin.read()
    finally:
        shutil.rmtree(home, ignore_errors=True)
