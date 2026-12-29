"""Writes progress/history.jsonl and blocks.jsonl of the 3 sample courses: 3 weeks of a simulated student.

The answers go through the real engine, so every number on the pages is a real result.
"""
import json
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugin/skills/from-zero-to-hero" / "scripts"))
from parts.engine import mastery, replay, review, study_day                # noqa: E402
from parts import exam                                                     # noqa: E402
from parts.files import BLOCKS, Course                                     # noqa: E402
from parts.study import Study                                              # noqa: E402

TODAY = date(2026, 12, 27)
CLASSES = {date(2026, 12, 7): "M01-C01", date(2026, 12, 9): "M01-C02", date(2026, 12, 11): "M01-C03", date(2026, 12, 15): "M02-C01"}
SEEDS = {"money-basics": 1391, "el-corazon": 7706, "independencia-do-brasil": 543}    # found by the search below
FREE = {date(2026, 12, 13), date(2026, 12, 19), date(2026, 12, 20)}
EXAM = {  # the 9 questions of part 1. A name after ">" = wrong, and the KT behind the option
    "money-basics": "percentage-m4 interest-m4 interest-rate-m4 simple-interest-m4 simple-total-m4 compound-interest-m4 "
                    "same-unit-m4>self monthly-rate-m4>same-unit time-effect-m4",
    "el-corazon": "corazon-m4 lado-derecho-m4 ventriculos-m4 valvula-tricuspide-m4 valvula-mitral-m4>valvula-tricuspide "
                  "valvulas-de-salida-m4 venas-cavas-m4 arteria-pulmonar-m4>aorta aorta-m4",
    "independencia-do-brasil": "bloqueio-continental-m4 chegada-1808-m4 abertura-dos-portos-m4 rio-sede-m4 novas-instituicoes-m4 "
                               "fim-da-proibicao-m4>self reino-unido-m4 d-joao-m4 revolucao-pernambucana-m4>revolucao-do-porto"}


def study(course, homes, name, seed):
    rnd, history, started = random.Random(seed), [], set()

    def add(at, **line):
        history.append({"at": at.isoformat(timespec="seconds"), **line})
        return at + timedelta(seconds=round(line["seconds"]) + rnd.randint(3, 9))

    def answer(at, question, place, right=None, picked=None, **more):
        k, level = question.rsplit("-", 1)
        expected = {"e": 13, "m": 27, "h": 45}[level[0]]
        seconds = max(6, round(expected * rnd.lognormvariate(0, .3)))
        if right is None:
            right = rnd.random() < {"e": .95, "m": .90, "h": .80}[level[0]]
        line = {"type": "answer", "place": place, "question": question, "right": right}
        q = course.questions[question]
        if len(q["kts"]) > 1:
            line["kts"] = q["kts"]
        if not right:                                                       # the KT behind one of the wrong options
            line["picked"] = picked or rnd.choice([w["kt"] for w in q["wrong"]] or ["self"])
        return add(at, **line, seconds=seconds, expected=expected, **more)

    day = min(CLASSES)
    while day <= TODAY:
        at, number = datetime(day.year, day.month, day.day, 19, rnd.randint(0, 25)), study_day(f"{day}T19:00:00")
        kts = replay(history)
        if day not in FREE:
            if day == TODAY:                                                # the exam comes first on the last day
                for q in EXAM[name].split():
                    q, _, picked = q.partition(">")
                    at = answer(at, q, "exam", not picked, picked, exam="M01-exam1", part=1)
            else:
                for k, levels in review(kts, number, 30):
                    for i, level in enumerate(levels):                      # like the real review: no exam question, no KT of a later class
                        some = [q["id"] for q in course.questions.values() if q["kts"][0] == k and q["level"] == level and not q["exam"] and set(q["kts"]) <= started]
                        at = answer(at, some[(day.toordinal() + i) % len(some)], "review")
            if day in CLASSES:
                for i, k in enumerate(k for k, c in homes.items() if c == CLASSES[day]):
                    started.add(k)
                    at = add(at, type="page", topic=k, seconds=round(24 * rnd.lognormvariate(0, .25)), expected=24)
                    if i % 2 == 0:
                        at = answer(at, f"{k}-e1", "class")
        day += timedelta(days=1)
    return history


def focus(history):
    """One focus block on every day with a review: the longest one that the work of the day fills. On one day the student was called away."""
    out = []
    for day in sorted({e["at"][:10] for e in history if e.get("place") == "review"}):
        some = [e for e in history if e["at"][:10] == day and e.get("place") != "exam"]
        work = sum(e["seconds"] + 7 for e in some)
        planned = max((n for n in BLOCKS if n <= work * 1.15), default=min(BLOCKS))
        active, start = min(work, planned), datetime.fromisoformat(some[0]["at"]) - timedelta(seconds=9)
        pause = [{"at": (start + timedelta(seconds=150)).isoformat(), "why": "hidden", "seconds": 170, "after": 150}] if day == "2026-12-17" else []
        out.append({"id": f"sample-{day}", "planned": planned, "start": start.isoformat(), "end": (start + timedelta(seconds=active + 170 * len(pause))).isoformat(), "active": active, "extra": 0,
                    "longest": max(150, active - 150) if pause else active, "pauses": pause, "how": "done" if active == planned else "left", "place": {"review": True}, "sessions": []})
    return out


def fits(course, homes, name, history):
    """A story that shows every status: 8 or 9 of 14, 2 of 6, 0 of 5, and the two wrong ones were strong before."""
    now, before = study_day(f"{TODAY}T20:00:00"), replay([e for e in history if e.get("place") != "exam"])
    m = mastery(replay(history), list(course.kts), now)["kts"]
    done = [k for k, x in m.items() if x["status"] in ("mastered", "refresh")]
    count = [sum(homes[k].startswith(x) for k in done) for x in ("M01", "M02", "M03")]
    wrong = [q.partition(">")[0].rsplit("-", 1)[0] for q in EXAM[name].split() if ">" in q]
    asked = [q.partition(">")[0].rsplit("-", 1)[0] for q in EXAM[name].split()]
    have = {x["status"] for x in m.values()}
    return (count in ([9, 2, 0], [8, 2, 0]) and all(.70 < before[k].recall(now) < .93 for k in wrong) and have >= {"mastered", "refresh", "almost", "learning"}
            and (name == "money-basics" or any(n >= 2 for x in m.values() for n in x.get("confused_with", {}).values()))
            and any(before[k].recall(now) < .70 for k in asked if k not in wrong)
            and 6 <= sum(len(v) for _, v in review(replay(history), now, 30)) <= 24)


if __name__ == "__main__":
    for name in EXAM:
        folder = ROOT / "tests/courses" / name
        course = Course(folder)
        homes = {k: x["home"] for k, x in course.kts.items()}
        for seed in range(SEEDS[name], 20000):
            history = study(course, homes, name, seed)
            if fits(course, homes, name, history):
                break
        else:
            sys.exit(f"{name}: no story found")
        (folder / "progress").mkdir(exist_ok=True)
        with open(folder / "progress/history.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n" for e in history)
        first = [q.partition(">")[0] for q in EXAM[name].split()]          # part 1 is answered, part 2 is open with one answer
        for f in ("5-questions/exams.txt", "progress/open-exam.json"):
            (folder / f).unlink(missing_ok=True)
        s = Study(folder, lambda: datetime(TODAY.year, TODAY.month, TODAY.day, 19, 20))
        s.c.history[:] = [e for e in s.c.history if e.get("place") != "exam"]
        rest = [q["id"] for q in exam.gather(s, "M01", "module")[0] if q["id"] not in first]
        assert len(first + rest) == 17, (first, rest)
        (folder / "5-questions/exams.txt").write_text(f"# M01-exam1 | module | M01 | {TODAY}\npart: {', '.join(first)}\npart: {', '.join(rest)}\n", "utf-8", newline="\n")
        q = next(course.questions[q] for q in rest if course.questions[q]["type"] in ("one", "two"))
        (folder / "progress/open-exam.json").write_text(json.dumps({"exam": "M01-exam1", "part": 2, "at": f"{TODAY}T19:20:00", "answers": {q["id"]: {"given": q["right"], "seconds": 33}},
                                                                    "later": [q["id"]], "on": rest.index(q["id"])}, ensure_ascii=False) + "\n", "utf-8", newline="\n")
        with open(folder / "progress/blocks.jsonl", "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n" for x in focus(history))
        if name == "money-basics":                                          # one is open: the window was closed after 96 seconds
            at = f"{TODAY}T19:41:36"
            (folder / "progress/open-block.json").write_text(json.dumps({"id": "sample-open", "planned": 420, "start": f"{TODAY}T19:40:00", "seen": at, "active": 96, "run": 0, "longest": 0, "pauses": [],
                                                                         "paused": {"at": at, "why": "leave"}, "place": {"review": True}, "sessions": [], "tab": "page", "seq": 9}) + "\n", "utf-8", newline="\n")
        now = study_day(f"{TODAY}T20:00:00")
        kts = replay(history)
        m = mastery(kts, list(course.kts), now)
        print(name, "seed", seed, "lines", len(history), "mastered", m["mastered"], "average", m["average"], "review today", sum(len(v) for _, v in review(kts, now, 30)))
        for k, x in m["kts"].items():
            if x["status"] != "new":
                print("   ", homes[k], f"{k:26} {x['status']:9} {x['recall']:.2f} days {x['right_days']} next {x['next']} exam {x['exam']} {x['confused_with'] or ''}")
