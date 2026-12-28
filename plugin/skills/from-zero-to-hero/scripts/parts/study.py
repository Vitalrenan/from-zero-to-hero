"""What happens while a student studies: the questions of today, the answers, and what is saved. No HTML and no network here.

Only this file writes into `progress`. Every answer is one new line in history.jsonl, written completely before the page gets its reply.
Everything else (mastery.json, the lists, the dashboard) is calculated from these lines, so it can always be made again.
"""
import json
import os
import re
import shutil
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

from . import answers, blind, engine, exam, graph
from .files import MINUTES, Course, void_answers

SECONDS = 40                                                                # one question, for "about 10 min"
ROUND = 15                                                                  # questions in one round
KEEP = 7                                                                    # copies of the last study days
FEELINGS = ("easy", "good", "hard")
TRIES = 2                                                                   # extra questions, when an error belonged to another KT


def minutes(questions):
    return max(1, round(questions * SECONDS / 60)) if questions else 0


def words(*texts):
    return sum(len(re.findall(r"\S*\w\S*", re.sub(r"<[^>]+>", " ", x or ""))) for x in texts)


def public(q):
    """A question as the page gets it: without the solution."""
    out = {"id": q["id"], "type": q["type"], "q": q["q"]}
    if q["type"] in ("one", "two", "picture"):
        out["options"] = blind.order(q)
    elif q["type"] == "pairs":
        out |= {"left": [a for a, _ in q["pairs"]], "options": blind.order(q)}
    elif q["type"] == "order":
        out["options"] = blind.order(q)
    if q.get("picture"):
        out["image"] = f"pages/{q['picture']}.jpg"
    return out


def solution(q):
    if q["type"] == "pairs":
        return [f"{a} → {b}" for a, b in q["pairs"]]
    return q["order"] if q["type"] == "order" else q["answers"][:1] if q["type"] in ("word", "number") else q["right"]


def judge(q, given):
    """(right, the KT behind the error). `given` is what the student chose: texts, pairs of texts, or what they typed."""
    if q["type"] in ("word", "number"):
        return answers.typed(q, given if isinstance(given, str) else ""), "self"
    given = given if isinstance(given, list) else []
    if q["type"] == "pairs":
        return sorted(tuple(map(str, x)) for x in given if isinstance(x, list)) == sorted(q["pairs"]), "self"
    if q["type"] == "order":
        return given == q["order"], "self"
    chosen = [w["kt"] for w in q["wrong"] if w["text"] in given]
    return sorted(map(str, given)) == sorted(q["right"]), next((k for k in chosen if k != "self"), "self")


def told(q, given):
    """The answer of the student, as text for the result page."""
    if q["type"] == "pairs" and isinstance(given, list):
        return [" → ".join(map(str, x)) for x in given if isinstance(x, list)]
    return [str(x) for x in given] if isinstance(given, list) else [str(given)] if given not in (None, "") else []


def seconds_for(q):
    """How long an average reader needs for this question."""
    text = [q["q"], *q["right"], *(w["text"] for w in q["wrong"]), *q["order"], *(x for p in q["pairs"] for x in p)]
    return engine.expected_seconds(words(*text), q["level"], bool(q.get("picture")))


def streak(days, today):
    """Study days in a row. One free day a week does not break it. Today is not over yet, so it never breaks it."""
    n, day, free = int(today in days), today - 1, None
    while True:
        if day in days:
            n += 1
        elif free is None or free - day >= 7:
            free = day
        else:
            return n
        day -= 1


class Wrong(Exception):
    """The page asked for something that does not fit. The text is for the page."""


class Study:
    def __init__(self, folder, clock=datetime.now):
        self.folder, self.clock, self.lock = Path(folder), clock, threading.RLock()
        self.progress = self.folder / "progress"
        self.seen = None
        self.load()

    # reading

    def load(self):
        """Reads the course again when Claude or the student changed a file."""
        look = [self.folder / x for x in ("course.json", "profile.json", "3-course/index.md", "3-course/journey.md", "4-knowledge/kt.txt", "4-knowledge/compare.txt")]
        look += [*self.folder.glob("5-questions/*.txt"), *self.folder.glob("3-course/M*/C*.md"), *(self.progress / x for x in ("history.jsonl", "marks.jsonl", "open-exam.json"))]
        now = {p: (s.st_mtime_ns, s.st_size) for p in look if p.exists() for s in [p.stat()]}
        if now != self.seen:
            self.c, self.seen = Course(self.folder), now
            self.kts = graph.active(self.c)
            self.settings = self._settings()

    def _settings(self):
        try:
            d = json.loads((self.progress / "settings.json").read_text("utf-8"))
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        goal = d.get("goal") if d.get("goal") in MINUTES.values() else MINUTES.get(self.c.course.get("minutes_a_day"), 30)
        feeling = d.get("feeling") if isinstance(d.get("feeling"), dict) else {}
        return {"celebrate": d.get("celebrate") is not False, "goal": goal, "theme": "dark" if d.get("theme") == "dark" else "light", "feeling": {k: v for k, v in feeling.items() if v in FEELINGS}}

    @property
    def today(self):
        return engine.study_day(self.clock().isoformat())

    @property
    def exam_day(self):
        d = self.c.course.get("exam_date")
        n = date.fromisoformat(d).toordinal() if d else None
        return n if n and n >= self.today else None

    def replay(self, until=None):
        return engine.replay(self.c.history, void_answers(self.c.marks), until)

    def read_kts(self):
        """KTs whose page was open. A review never asks about something that was not explained yet."""
        return {k for e in self.c.history if e["type"] == "page" for k in e.get("kts") or [e["topic"]]}

    def marked(self):
        """{id: mark} that nobody has answered yet."""
        out = {}
        for m in self.c.marks:
            out.pop(m["id"], None) if "solved" in m else out.setdefault(m["id"], m)
        return out

    # the classes

    def ready(self, cid):
        """This class is written, and so are the questions of its module."""
        return cid in self.c.classes and (self.folder / "5-questions" / f"{cid[:3]}.txt").exists()

    def done(self):
        """Classes whose KTs were all read."""
        read, homes = self.read_kts(), {}
        for k, x in self.kts.items():
            homes.setdefault(x["home"], set()).add(k)
        return [x["id"] for x in self.c.classes_in_order() if homes.get(x["id"], {None}) <= read]

    # the review of today

    def review(self):
        """[(kt, question)]: what is still open today. It comes from the memory of yesterday, so the list stays the same when the page is closed
        in the middle, and it only gets shorter."""
        today, read = self.today, self.read_kts()
        before = {k: x for k, x in self.replay(until=today - 1).items() if k in self.kts}
        fresh = [e for e in self.c.history if e["type"] == "answer" and engine.study_day(e["at"]) == today and e["place"] in ("review", "exam")]
        used, rows = {e["question"] for e in self.c.history if e["type"] == "answer" and engine.study_day(e["at"]) == today}, []
        for k, levels in engine.review(before, today, self.settings["goal"], self.exam_day):
            mine = [e for e in fresh if e["question"].rsplit("-", 1)[0] == k]
            counted = [e for e in mine if e["right"] or engine.blamed(e, before) == k]      # an error of another KT: one more question
            if any(not e["right"] for e in counted) or len(mine) >= len(levels) + TRIES:
                continue
            row = []
            for i, level in enumerate(levels[len(counted):], len(counted)):
                q = self.pick(k, level, read, used, neutral=len(levels) == 3 and level == levels[-1]
                              and not any(self.c.questions.get(x, {}).get("scene") == "neutral" for x in [e["question"] for e in counted] + [y["id"] for _, y in row]))
                if q:
                    used.add(q["id"])
                    row.append((i, q))
            rows += row
        return [q for _, q in sorted(rows, key=lambda x: x[0])]             # the three questions of a final check do not stand together

    def round(self):
        """The next questions, for the page: 15 at most."""
        with self.lock:
            self.load()
            some = self.review()
            return {"questions": [public(q) for q in some[:ROUND]], "left": max(0, len(some) - ROUND)}

    def pick(self, k, level, read, used=(), neutral=False, exam=False):
        """One question about this KT: a new one first, then the one that was asked longest ago."""
        last = {}
        for e in self.c.history:
            if e["type"] == "answer":
                last[e["question"]] = e["at"]
        some = [q for q in self.c.questions.values() if q["kts"][0] == k and q["exam"] == exam and q["id"] not in used and set(q["kts"]) <= read | {k}]
        near = {"easy": ("easy", "medium", "hard"), "medium": ("medium", "hard", "easy"), "hard": ("hard", "medium", "easy")}[level]
        marked = self.marked()
        rank = lambda q: (neutral and q["scene"] != "neutral", near.index(q["level"]), q["id"] in marked, last.get(q["id"], ""), q["id"])
        return min(some, key=rank, default=None)

    # everything that the pages show

    def state(self):
        with self.lock:
            self.load()
            today, kts = self.today, self.replay()
            m = engine.mastery(kts, list(self.kts), today, self.exam_day)
            self._save("mastery.json", m)
            done, order = self.done(), self.c.classes_in_order()
            now = next((x["id"] for x in order if x["id"] not in done), None)
            left, days = self.review(), {engine.study_day(e["at"]) for e in self.c.history}
            last = max((d for d in days if d < today), default=None)
            asked = [e for e in self.c.history if e["type"] == "answer" and e["place"] == "review" and engine.study_day(e["at"]) == today]
            return {
                "today": date.fromordinal(today).isoformat(), "first": not days, "away": today - last if last and today not in days else 0,
                "now": now, "nowReady": bool(now) and self.ready(now), "done": done,
                "kts": {k: {"status": x["status"], "days": x["right_days"], "recall": x["recall"], "next": x["next"], "exam": x.get("exam"),
                            "last": self._last(k)} for k, x in m["kts"].items()},
                "exams": exam.view(self, done), "examIn": self.exam_day - today if self.exam_day else None, "settings": self.settings,
                "dash": {"review": {"questions": len(left), "minutes": minutes(len(left)), "asked": len(asked),
                                    "room": engine.room_for_a_class(len(left), self.settings["goal"])}, "mastered": m["mastered"], "average": m["average"], "examRight": sum(x.get("exam") == "right" for x in m["kts"].values()),
                         "weak": self.weak(kts, m), "ready": self.readiness(m), "growth": self.growth(days), "weeks": self.weeks(), "streak": streak(days, today)}}

    def _last(self, k, most=5):
        """The last answers about this KT, the newest first."""
        some = [e for e in self.c.history if e["type"] == "answer" and e["question"].rsplit("-", 1)[0] == k and e["place"] != "again"][-most:]
        return [{"day": date.fromordinal(engine.study_day(e["at"])).isoformat(), "right": e["right"], "place": e["place"]} for e in reversed(some)]

    def weak(self, kts, m, most=3):
        """The weakest KTs with the best reason that the engine knows."""
        needs, found = {k: x["needs"] for k, x in self.kts.items()}, []
        for k, x in sorted(((k, x) for k, x in m["kts"].items() if x["status"] != "new"), key=lambda i: i[1]["recall"]):
            base = engine.cause(k, kts, needs, m_day(m))
            other, n = max(((o, n) for o, n in x["confused_with"].items() if o in self.kts), key=lambda i: i[1], default=(None, 0))
            if base:
                found.append({"kt": k, "why": "base_weak", "other": base})
            elif n >= 2 and x["status"] != "mastered":
                found.append({"kt": k, "why": "confused", "other": other, "n": n})
            elif x["exam"] == "wrong":
                found.append({"kt": k, "why": "wrong_in_exam"})
            elif kts[k].wrong_days >= 2:
                found.append({"kt": k, "why": "wrong_days", "n": kts[k].wrong_days})
        first = ("base_weak", "confused", "wrong_in_exam", "wrong_days")     # the clearest reason first
        return sorted(found, key=lambda w: first.index(w["why"]))[:most]

    def readiness(self, m):
        """Only with the guide of the real exam: what is probably remembered today, with the weights of the exam. An estimate."""
        g = self.c.guide
        if not g:
            return None
        part = lambda p: sum(m["kts"][k]["recall"] for k in p["kts"] if k in m["kts"]) / max(1, len(p["kts"]))
        rows = [{"name": p["name"], "share": p["share"] / 100, "recall": round(part(p), 2)} for p in g["parts"]]
        return {"now": round(sum(p["share"] / 100 * part(p) for p in g["parts"]), 2), "pass": g["pass"], "rows": rows}

    def growth(self, days):
        """Mastered KTs on every day since the start."""
        if not days:
            return []
        out, void = [], void_answers(self.c.marks)
        for day in range(min(days), self.today + 1):
            if day in days or not out:
                then = engine.replay(self.c.history, void, until=day)
                n = sum(1 for k, x in then.items() if k in self.kts and x.mastered)
            out.append({"day": date.fromordinal(day).isoformat(), "n": n})
        return out

    def weeks(self, most=8):
        """Minutes of study in the last weeks. The last one ends today."""
        out = {}
        for e in self.c.history:
            back = (self.today - engine.study_day(e["at"])) // 7
            if 0 <= back < most:
                out[back] = out.get(back, 0) + e["seconds"]
        return [{"until": date.fromordinal(self.today - 7 * i).isoformat(), "minutes": round(out.get(i, 0) / 60)} for i in range(max(out, default=-1) + 1)]

    # what the student does

    def page(self, cid, n, seconds):
        """A page was read. n = its number in the class, from 1."""
        with self.lock:
            self.load()
            topics = [t for ch in self.c.classes.get(str(cid), {"chapters": []})["chapters"] for t in ch["topics"]]
            if not (type(n) is int and 0 < n <= len(topics)):
                raise Wrong("no such page")
            t = topics[n - 1]
            kts = [k for k in t.get("kt") or t.get("uses", []) if k in self.kts]
            if not kts:
                return {}
            expected = engine.expected_seconds(words(t["title"], t["idea"], *t["bullets"], t.get("world", {}).get("text")), "page", True)
            line = {"at": self._at(), "type": "page", "topic": kts[0], **({"kts": kts} if len(kts) > 1 else {}), "class": cid, "page": n,
                    "seconds": self._seconds(seconds), "expected": expected}
            speed = engine.Speed()
            for e in self.c.history:
                if e["type"] == "page":
                    speed.page(e["seconds"], e["expected"])
            self._add("history.jsonl", line)
            if speed.pace(line["seconds"], expected) == "slow" and kts[0] not in self.marked():
                self._add("marks.jsonl", {"at": line["at"], "id": kts[0], "why": "slow page", "page": f"{cid}-p{n}"})
            return {}

    def answer(self, qid, given, seconds, place):
        """One answer in a class or a review. Returns what the page says about it."""
        with self.lock:
            self.load()
            q = self.c.questions.get(qid) if isinstance(qid, str) else None
            if not q or not isinstance(place, str) or place not in ("class", "review", "again"):
                raise Wrong("no such question")
            today = self.today
            before = {k: x for k, x in self.replay().items()}
            if place == "review" and qid not in {x["id"] for x in self.review()}:
                place = "again"                                             # answered already: it does not count a second time
            if place == "class" and any(e["type"] == "answer" and e["question"] == qid and engine.study_day(e["at"]) == today for e in self.c.history):
                place = "again"
            right, picked = judge(q, given)
            self._add("history.jsonl", self._line(q, right, picked, seconds, place))
            after = self.replay()
            out = {"right": right, "why": q["why"], "solution": solution(q), "kt": q["kts"][0], "place": place,
                   "mastered": [k for k in q["kts"] if k in after and after[k].mastered and not (k in before and before[k].mastered)]}
            if not right and picked != "self" and after.get(q["kts"][0]) and after[q["kts"][0]].confused.get(picked, 0) >= 2 \
                    and any({picked, q["kts"][0]} == set(x["kts"]) for x in self.c.compare):
                out["compare"] = [q["kts"][0], picked]
            if not right and place == "review":
                self._doubt(q, before)
            return out

    def _line(self, q, right, picked, seconds, place, **more):
        return {"at": self._at(), "type": "answer", "place": place, "question": q["id"], **({"kts": q["kts"]} if len(q["kts"]) > 1 else {}), "right": right,
                **({} if right else {"picked": picked}), "seconds": self._seconds(seconds), "expected": seconds_for(q), **more}

    def _doubt(self, q, before):
        """The student knows the KT, but this question was wrong two times: perhaps the question is bad."""
        x = before.get(q["kts"][0])
        wrong = sum(e["type"] == "answer" and e["question"] == q["id"] and not e["right"] and e["place"] != "again" for e in self.c.history)
        if x and wrong >= 2 and x.score >= engine.FRESH and q["id"] not in self.marked():
            self._add("marks.jsonl", {"at": self._at(), "id": q["id"], "why": "check"})

    def mark(self, id_, note="", page=None):
        """The button "Not clear"."""
        with self.lock:
            self.load()
            if not isinstance(id_, str) or id_ not in self.c.questions and id_ not in self.kts:
                raise Wrong("nothing to mark")
            page = {"page": page} if isinstance(page, str) and re.fullmatch(r"M\d\d-C\d\d-p\d+", page) else {}
            self._add("marks.jsonl", {"at": self._at(), "id": id_, "why": "not clear", **({"note": note.strip()[:500]} if isinstance(note, str) and note.strip() else {}), **page})
            return {}

    def change(self, **new):
        """The settings: celebrate, goal, theme = light | dark, feeling = [class, easy | good | hard]"""
        with self.lock:
            self.load()
            if type(new.get("celebrate")) is bool:
                self.settings["celebrate"] = new["celebrate"]
            if type(new.get("goal")) is int and new["goal"] in MINUTES.values():
                self.settings["goal"] = new["goal"]
            if new.get("theme") in ("light", "dark"):
                self.settings["theme"] = new["theme"]
            if isinstance(new.get("feeling"), list) and len(new["feeling"]) == 2 and all(isinstance(x, str) for x in new["feeling"]) and new["feeling"][0] in self.c.classes and new["feeling"][1] in FEELINGS:
                self.settings["feeling"][new["feeling"][0]] = new["feeling"][1]
            self._save("settings.json", self.settings)
            return self.settings

    # writing

    def _at(self):
        """Now, and never before the last line: when the clock of the computer goes back, the order stays."""
        now = self.clock().isoformat(timespec="seconds")
        return max(now, self.c.history[-1]["at"]) if self.c.history and now[:10] == self.c.history[-1]["at"][:10] else now

    @staticmethod
    def _seconds(value):
        return round(min(3600, max(0, value))) if type(value) in (int, float) and value == value else 0

    def _backup(self):
        """Once on every study day, before the first change: a copy of yesterday. The last 7 stay."""
        some = [p for p in self.progress.glob("*.json*") if p.suffix in (".json", ".jsonl")]
        to = self.progress / "backup" / date.fromordinal(self.today).isoformat()
        if to.exists() or not some:
            return
        part = to.with_name(to.name + ".part")
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True)
        for p in some:
            shutil.copy2(p, part / p.name)
        part.rename(to)
        for old in sorted(p for p in to.parent.iterdir() if re.fullmatch(r"\d{4}-\d\d-\d\d", p.name))[:-KEEP]:
            shutil.rmtree(old, ignore_errors=True)

    def _add(self, name, *lines):
        """One line, or some that belong together: all of them or none."""
        self.progress.mkdir(exist_ok=True)
        self._backup()
        path = self.progress / name
        data = "".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n" for x in lines).encode("utf-8")
        with open(path, "ab+") as f:
            if f.tell():
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":                                      # the computer went off in the middle of a line
                    data = b"\n" + data
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        (self.c.history if name == "history.jsonl" else self.c.marks).extend(lines)
        s = path.stat()
        self.seen[path] = (s.st_mtime_ns, s.st_size)

    def _save(self, name, d):
        """A file that is made again and again. Never half of it."""
        text = json.dumps(d, ensure_ascii=False, indent=1) + "\n"
        path = self.progress / name
        try:
            if path.read_text("utf-8") == text:
                return
        except (OSError, ValueError):
            pass
        self.progress.mkdir(exist_ok=True)
        part = path.with_name(name + ".part")
        part.write_text(text, "utf-8", newline="\n")
        for i in range(20):
            try:
                os.replace(part, path)
                return
            except PermissionError:                                         # Windows: a virus scanner looks at it just now
                threading.Event().wait(.05)
        part.unlink(missing_ok=True)


def m_day(m):
    return date.fromisoformat(m["day"]).toordinal()
