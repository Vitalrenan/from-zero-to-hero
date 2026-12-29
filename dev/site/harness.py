"""Study servers for the browser tests: copies of the 3 sample courses, each one with the story of make_history.py and once without any progress.

python dev/site/harness.py [kinds]   prints one line with JSON: {"en": address, "en-new": address, …}. It stops when its input is closed.
kinds: "" with the story, "new" without progress, "focus" and "gym" with the story again, "care" with drawings in steps. Two of them: ",new"
More than the real server: /api/clock {"at": "2027-01-03T19:00:00"} sets the time, {"plus": 30} lets seconds pass, /api/engine gives what the engine
says about history.jsonl.
"""
import json
import os
import re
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

    def add(self, seconds):
        self.at += timedelta(seconds=seconds)

    def __call__(self):
        return self.at + (datetime.now() - self.real)


def drawings(folder):
    """The samples have no drawing in steps, and none for a wrong option. This copy gets one of each."""
    c = Course(folder)
    first = c.classes_in_order()[0]["id"]
    page = next(folder.glob(f"3-course/{first[:3]}*/{first[4:]}*.md"))
    page.write_text(re.sub(r"(?m)^diagram: .*$", "diagram: illustration | 1 2 3 :: user Alessandra + arrow 1 2 + server Internacional | 4 5 6 :: server Internacional + arrow 3 4 + file Documento",
                           page.read_text("utf-8"), count=1), "utf-8")
    q = next(q for ch in c.classes[first]["chapters"] for t in ch["topics"] for q in t.get("exercise", ()))
    some = folder / "5-questions" / f"{first[:3]}.txt"
    head, rest = some.read_text("utf-8").split(f"id: {q} ")
    some.write_text(f"{head}id: {q} " + rest.replace("\n! ", f"\nmistake: {c.questions[q]['wrong'][0]['text']} | illustration | 7 8 9 :: coin Moneda\n! ", 1), "utf-8")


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
        clock.set(d["at"]) if "at" in d else clock.add(d["plus"])
        return {}

    def ask_engine(d):
        """Calculated from the saved file only, without the server."""
        c = Course(folder)
        history = read_history(Path(folder) / "progress" / "history.jsonl", [])
        today = engine.study_day(clock().isoformat())
        m = engine.mastery(engine.replay(history, now=clock().astimezone()), list(active(c)), today, study.exam_day)
        ready = None
        if c.guide:                                                         # by hand: .45 * M01 + .3 * M02 + .25 * M03
            mean = lambda k: (lambda some: sum(some) / len(some))([x["recall"] for i, x in m["kts"].items() if c.kts[i]["home"].startswith(k)])
            ready = .45 * mean("M01") + .3 * mean("M02") + .25 * mean("M03")
        first = {}                                                          # {kt: the day on which its page was read}
        for e in history:
            if e["type"] == "page":
                first.setdefault(e["topic"], engine.date.fromordinal(engine.study_day(e["at"])).isoformat())
        return {"lines": len(history), "ready": ready, "first": first, **m,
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
            for kind in ("-new",) if OWN else [x and f"-{x}" for x in (sys.argv[1] if sys.argv[1:] else ",new").split(",")]:
                to = home / (source.name + kind)
                shutil.copytree(source, to)
                if kind == "-new":
                    shutil.rmtree(to / "progress", ignore_errors=True)
                if kind == "-care":
                    drawings(to)
                out[lang + kind] = run(to, "2026-12-28T19:00:00")
        print(json.dumps(out), flush=True)
        sys.stdin.read()
    finally:
        shutil.rmtree(home, ignore_errors=True)
