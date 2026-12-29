"""The exams: which questions, in which parts, what is kept while one is open, and the result.

An exam has a key: `M01` (module exam), `final`, or `mock` (only with 5-questions/guide.txt). Its blocks stand in 5-questions/exams.txt:
M01-exam1, then M01-retake1 with the KTs that were wrong, M01-retake2 … A retake needs a new day.
Every function gets the `Study` of the course, because the same answers count for the exam and for the memory.
"""
import os
import random
import re
from datetime import date

from . import engine, quality, study as st

PART = 15                                                                   # questions in one part, at most
FINAL = 60                                                                  # questions in the final exam, at most
MIXED = 4                                                                   # one question that mixes ideas for so many KTs
OLD = 2                                                                     # easy questions about older modules, to start with


def sizes(n):
    """17 -> [9, 8]: as few parts as possible, all of about the same size."""
    parts = -(-n // PART)
    return [n // parts + (i < n % parts) for i in range(parts)] if n else []


def key(x):
    return x["id"].rsplit("-", 1)[0]


def keys(s):
    return [m["id"] for m in s.c.index["modules"]] + ["final"] + (["mock"] if s.c.guide else [])


def homes(s, k):
    """The KTs of an exam, in the order of the course."""
    return [x for x, about in s.kts.items() if about["home"] and (k in ("final", "mock") or about["home"].startswith(k))]


def ready(s, k, done=None):
    """All classes were read."""
    done = s.done() if done is None else done
    mine = [x["id"] for m in s.c.index["modules"] if k in ("final", "mock", m["id"]) for x in m["classes"]]
    return bool(mine and homes(s, k)) and all(x in done for x in mine)


# the questions

class Chooser:
    """Takes one question after the other. New ones first."""

    def __init__(self, s, k):
        order = [m["id"] for m in s.c.index["modules"]]
        last = order.index(k) if k in order else len(order)
        self.s, self.used, self.need = s, set(), []
        self.known = {x for x, about in s.kts.items() if about["home"] and order.index(about["home"][:3]) <= last}
        self.seen, self.marked = {}, s.marked()
        for e in s.c.history:
            if e["type"] == "answer":
                self.seen[e["question"]] = e["at"]

    def take(self, k, levels=("medium", "hard"), neutral=False, mixed=None, must=True):
        """The best question about this KT, or None. A KT without a new question is noted in `need`, for Claude."""
        some = [q for q in self.s.c.questions.values() if q["kts"][0] == k and q["id"] not in self.used and set(q["kts"]) <= self.known
                and (mixed is None or (len(q["kts"]) > 1) == mixed)]
        new = lambda q: q["id"] not in self.seen and q["level"] in levels and q["id"] not in self.marked and (not neutral or q["scene"] == "neutral")
        near = [*levels, *(x for x in ("medium", "hard", "easy") if x not in levels)]
        rank = lambda q: (not new(q), q["level"] not in levels, q["id"] in self.seen, neutral and q["scene"] != "neutral", not q["exam"], near.index(q["level"]), self.seen.get(q["id"], ""), q["id"])
        q = min(some, key=rank, default=None)
        if not (q and new(q)):
            if not must:
                return None
            self.need.append(k)
        if q:
            self.used.add(q["id"])
        return q


def gather(s, k, kind):
    """(questions in their order, KTs that need a new question). Nothing is written."""
    c, own, take = s.c, homes(s, k), Chooser(s, k)
    kts, dice = s.replay(), random.Random(f"{k} {len([x for x in c.exams if key(x) == k])}")
    recall = lambda x: kts[x].recall(s.today) if x in kts else 0
    first = []
    if kind == "retake":
        some = [take.take(x, ("hard", "medium"), neutral=k in ("final", "mock")) for x in wrong(s, k)]
    elif kind == "mock":
        some = _mock(c.guide, take, dice)
    else:
        neutral = kind == "final"
        mixed = len(own) // MIXED
        if neutral:                                                         # what is not mastered comes first
            own = sorted(own, key=lambda x: (bool(x in kts and kts[x].mastered), recall(x)))
            mixed = min(mixed, FINAL // (MIXED + 1))
            own = own[:FINAL - mixed]
        some = [take.take(x, neutral=neutral) for x in own]
        pool = [x for x in own if any(q["kts"][0] == x and len(q["kts"]) > 1 for q in c.questions.values())]
        dice.shuffle(pool)
        for x in pool:
            q = mixed and take.take(x, ("hard",), neutral, mixed=True, must=False)
            if q:
                some.append(q)
                mixed -= 1
        order = [m["id"] for m in c.index["modules"]]
        if k in order and order.index(k):
            old = sorted((x for x in s.kts if s.kts[x]["home"] and order.index(s.kts[x]["home"][:3]) < order.index(k)), key=lambda x: (recall(x), x))
            for x in old:
                q = len(first) < OLD and take.take(x, ("easy",), mixed=False, must=False)
                if q:
                    first.append(q)
            for x in old:                                                   # every easy one was seen: then one that was seen long ago
                if len(first) < OLD and x not in {q["kts"][0] for q in first}:
                    need = list(take.need)
                    q, take.need = take.take(x, ("easy",), mixed=False), need
                    first += [q] if q else []
    some = [q for q in some if q]
    dice.shuffle(some)
    return first + some, take.need


def _mock(guide, take, dice):
    """As many questions as the real exam, with its weights."""
    n, parts, out = guide["questions"], guide["parts"], []
    exact = [n * p["share"] / 100 for p in parts]
    count = [int(x) for x in exact]
    for i in sorted(range(len(parts)), key=lambda i: count[i] - exact[i])[:n - sum(count)]:
        count[i] += 1
    for p, left in zip(parts, count):
        own = [x for x in p["kts"] if x in take.known]
        dice.shuffle(own)
        turn = 0
        while left and own and turn < 12:                                   # every KT once, then again
            for x in own[:left]:
                q = take.take(x, ("hard", "medium") if turn % 2 else ("medium", "hard"), neutral=True)
                if q:
                    out.append(q)
                    left -= 1
            turn += 1
    return out


def next_kind(s, k):
    """(kind of the next block, None) or (None, the block that is not finished)."""
    mine, done = [x for x in s.c.exams if key(x) == k], results(s)
    if not mine:
        return ("module" if k.startswith("M") else k), None
    last = mine[-1]
    if len(done.get(last["id"], {})) < len(last["parts"]):
        return None, last
    return "retake", None


def make(s, k, kind):
    """Writes a new block into exams.txt and returns it."""
    some, _ = gather(s, k, kind)
    if not some:
        raise st.Wrong("no questions")
    word = "retake" if kind == "retake" else "exam"
    n = 1 + max((int(x["id"].rpartition(word)[2]) for x in s.c.exams if key(x) == k and word in x["id"].rsplit("-", 1)[1]), default=0)
    parts, at = [], 0
    for size in sizes(len(some)):
        parts.append([q["id"] for q in some[at:at + size]])
        at += size
    block = f"# {k}-{word}{n} | {kind} | {k if k.startswith('M') else 'all'} | {date.fromordinal(s.today).isoformat()}\n" + "".join(f"part: {', '.join(p)}\n" for p in parts)
    path = s.folder / "5-questions/exams.txt"
    before = path.read_text("utf-8").rstrip() + "\n\n" if path.exists() and path.read_text("utf-8").strip() else ""
    part = path.with_name("exams.txt.part")
    part.write_text(before + block, "utf-8", newline="\n")
    os.replace(part, path)
    s.load()
    return s.c.exams[-1]


def wanted(s, k, need, kind):
    """For Claude: which questions to write. The id is free, and a KT never gets more than its number of questions."""
    out, most = [], sum(quality.amount(quality.size(s.c))[0].values())
    asked = [e["question"] for e in s.c.history if e["type"] == "answer"]
    for x in dict.fromkeys(need):
        mine = [q for q in s.c.questions.values() if q["kts"][0] == x]
        level = "hard" if kind == "retake" else "medium"
        n = 1 + max((int(re.search(r"\d+$", i)[0]) for i in [*(q["id"] for q in mine), *asked] if re.fullmatch(rf"{x}-{level[0]}\d+", i)), default=0)
        old = max((q for q in mine if q["level"] == level), key=lambda q: asked.count(q["id"]), default=None)
        out.append(f"{x}-{level[0]}{n} | {level} | exam: yes" + (" | scene: neutral" if kind in ("final", "mock") or k in ("final", "mock") else "")
                   + (f"   and delete {old['id']} (asked {asked.count(old['id'])} times)" if len(mine) >= most and old else ""))
    return out


# what was answered

def results(s):
    """{exam: {part: its lines}}, in the order of the answers."""
    out = {}
    for e in s.c.history:
        if e["type"] == "answer" and e["place"] == "exam":
            out.setdefault(e["exam"], {}).setdefault(e.get("part", 1), []).append(e)
    return out


def _blame(e, kts):
    """The KT that this answer says something about."""
    return e["question"].rsplit("-", 1)[0] if e["right"] else engine.blamed(e, kts)


def wrong(s, k):
    """The KTs with an error in the last exam with this key."""
    done, mine = results(s), [x for x in s.c.exams if key(x) == k]
    if not mine:
        return []
    kts = s.replay()
    return list(dict.fromkeys(b for part in done.get(mine[-1]["id"], {}).values() for e in part if not e["right"] for b in [_blame(e, kts)] if b in s.kts))


def _questions(s, x, part):
    """The questions of a part that still exist."""
    return [s.c.questions[q] for q in x["parts"][part - 1]["questions"] if q in s.c.questions]


def about(s, k, done_classes):
    """What the pages show about one exam."""
    kind, open_ = next_kind(s, k)
    done, mine = results(s), [x for x in s.c.exams if key(x) == k]
    own = homes(s, k)
    if mine:
        x = mine[-1]
        parts, right = [len(p["questions"]) for p in x["parts"]], done.get(x["id"], {})
        out = {"id": x["id"], "kind": x["kind"], "parts": parts, "done": [sum(e["right"] for e in right[i]) if i in right else None for i in range(1, len(parts) + 1)] if right else []}
    else:
        first = k in [m["id"] for m in s.c.index["modules"][:1]]
        n = s.c.guide["questions"] if k == "mock" else min(FINAL, len(own) + len(own) // MIXED) + (0 if first or k == "final" else OLD)
        out = {"id": None, "kind": kind, "parts": sizes(n), "done": []}
    out |= {"ready": bool(mine) or ready(s, k, done_classes), "minutes": minutes(s, k, sum(out["parts"]))}
    if open_:
        n = next(i for i in range(1, len(open_["parts"]) + 1) if i not in done.get(open_["id"], {}))
        out["next"] = {"part": n, "questions": out["parts"][n - 1], "minutes": minutes(s, k, out["parts"][n - 1])}
    elif not mine and out["ready"]:
        out["next"] = {"part": 1, "questions": out["parts"][0], "minutes": minutes(s, k, out["parts"][0])}
    elif mine and (again := wrong(s, k)):
        last = max(engine.study_day(e["at"]) for part in done[mine[-1]["id"]].values() for e in part)
        out["retake"] = {"n": len(again), "from": date.fromordinal(last + 1).isoformat(), "open": s.today > last}
    return out


def minutes(s, k, n):
    guide = s.c.guide
    return max(1, round(n * guide["minutes"] / guide["questions"])) if k == "mock" and guide.get("minutes") else st.minutes(n)


def view(s, done_classes):
    """Everything about exams for the pages."""
    if not s.c.index or not s.c.questions:
        return None
    every = {k: about(s, k, done_classes) for k in keys(s) if homes(s, k)}
    blocks, out = {x["id"]: x for x in s.c.exams}, []
    for name, parts in results(s).items():
        for n, lines in parts.items():
            if name in blocks:
                out.append({"exam": name, "key": name.rsplit("-", 1)[0], "kind": blocks[name]["kind"], "part": n, "parts": len(blocks[name]["parts"]),
                            "day": date.fromordinal(engine.study_day(lines[-1]["at"])).isoformat(), "right": sum(e["right"] for e in lines), "of": len(lines)})
    now = _open(s)
    return {"modules": {k: x for k, x in every.items() if k.startswith("M")}, "final": every.get("final"), "mock": every.get("mock"),
            "open": now and {"key": now["exam"].rsplit("-", 1)[0], "part": now["part"], "answered": len(now["answers"])}, "results": out[::-1]}


# while an exam is open

def waiting(s):
    """The questions of all parts that are made and not handed in. Before the exam nobody may see their answers."""
    done = results(s) if s.c.exams else {}
    return {q for x in s.c.exams for n, part in enumerate(x["parts"], 1) if n not in done.get(x["id"], {}) for q in part["questions"]}


def _open(s):
    """The part that was started and not handed in, or None."""
    d = s.c.open_exam
    x = next((x for x in s.c.exams if d and x["id"] == d["exam"]), None)
    if not x or not 1 <= d["part"] <= len(x["parts"]) or d["part"] in results(s).get(x["id"], {}):
        return None                                                         # handed in already, only the file is still there
    return d


def _keep(s, d):
    s._save("open-exam.json", d)
    path = s.progress / "open-exam.json"
    s.c.open_exam = d
    s.seen[path] = (path.stat().st_mtime_ns, path.stat().st_size)


def start(s, k):
    """The next part of this exam, or the one that was closed in the middle. Makes the exam when there is none."""
    with s.lock:
        s.load()
        now = _open(s)
        if now and key({"id": now["exam"]}) != k:
            return {"busy": key({"id": now["exam"]})}
        if not now:
            if k not in keys(s):
                raise st.Wrong("no such exam")
            kind, x = next_kind(s, k)
            if not x:
                info = about(s, k, s.done())
                if not info["ready"] or kind == "retake" and not info.get("retake", {}).get("open"):
                    raise st.Wrong("not now")
                x = make(s, k, kind)
            part = next(i for i in range(1, len(x["parts"]) + 1) if i not in results(s).get(x["id"], {}))
            now = {"exam": x["id"], "part": part, "at": s._at(), "answers": {}, "later": [], "on": 0}
            _keep(s, now)
        x = next(x for x in s.c.exams if x["id"] == now["exam"])
        some = _questions(s, x, now["part"])
        seen = {e["question"] for e in s.c.history if e["type"] == "answer"}
        return {"exam": x["id"], "key": k, "kind": x["kind"], "part": now["part"], "parts": len(x["parts"]), "questions": [st.public(q) for q in some],
                "answers": {q["id"]: now["answers"][q["id"]] for q in some if q["id"] in now["answers"]}, "later": now.get("later", []), "on": min(now.get("on", 0), len(some)),
                "minutes": minutes(s, k, len(some)), "seen": sum(q["id"] in seen and q["level"] != "easy" for q in some)}


def allowed(v):
    """Only what a page can really send."""
    text = lambda x: isinstance(x, str) and len(x) <= 400
    return text(v) or isinstance(v, list) and 0 < len(v) <= 12 and all(text(x) or isinstance(x, list) and len(x) == 2 and all(map(text, x)) for x in v)


def save(s, d):
    """Every change of the student, at once: {"exam", "part", "answers": {question: {"given", "seconds"}}, "later": [question], "on": place}"""
    with s.lock:
        s.load()
        now = _open(s)
        if not now or d.get("exam") != now["exam"] or d.get("part") != now["part"]:
            raise st.Wrong("this part is not open")
        x = next(x for x in s.c.exams if x["id"] == now["exam"])
        mine = {q["id"] for q in _questions(s, x, now["part"])}
        got, later = d.get("answers"), d.get("later")
        answers = {q: {"given": a["given"], "seconds": s._seconds(a.get("seconds")), **st.activity.timing(a)} for q, a in got.items() if q in mine and isinstance(a, dict) and allowed(a.get("given"))} if isinstance(got, dict) else {}
        on = d.get("on")
        _keep(s, {**now, "answers": answers, "later": [q for q in later if isinstance(q, str) and q in mine] if isinstance(later, list) else [], "on": on if type(on) is int and 0 <= on <= 15 else 0})
        return {}


def send(s, d):
    """The part is handed in. All answers are written together, then they count."""
    with s.lock:
        save(s, d)
        now = s.c.open_exam
        x = next(x for x in s.c.exams if x["id"] == now["exam"])
        lines = []
        for q in _questions(s, x, now["part"]):
            a = now["answers"].get(q["id"], {"given": None, "seconds": 0})
            right, picked = st.judge(q, a["given"])
            lines.append(s._line(q, right, picked, a["seconds"], "exam", choices=a["given"], exam=x["id"], part=now["part"], given=st.told(q, a["given"])))
            s.stamp(lines[-1], a)
            if a["given"] is None:                                          # no answer is no answer in one second. The real time is in the visits
                lines[-1].update(seconds=lines[-1]["expected"], active=0)
        s._add("history.jsonl", *lines)
        (s.progress / "open-exam.json").unlink(missing_ok=True)
        s.c.open_exam = {}
        s.seen.pop(s.progress / "open-exam.json", None)
        return {"exam": x["id"], "part": now["part"]}


def result(s, name, part):
    """The page after a part: every answer, and what changed for every KT."""
    with s.lock:
        s.load()
        x, done = next((x for x in s.c.exams if x["id"] == name), None), results(s)
        if not x or type(part) is not int or part not in done.get(name, {}):
            raise st.Wrong("no such result")
        history, lines, k = s.c.history, done[name][part], key(x)
        void, day = st.void_answers(s.c.marks), engine.study_day(lines[0]["at"])
        first, last = history.index(lines[0]), max(i for i, e in enumerate(history) if e is lines[-1])
        before, after = engine.replay(history[:first], void), engine.replay(history[:last + 1], void)
        rows, answers = {}, []
        for e in lines:
            b, q = _blame(e, after), s.c.questions.get(e["question"])
            if b in s.kts:
                rows[b] = rows.get(b, True) and e["right"]
            if q:
                answers.append({**st.feedback_visual(q, e.get("given"), s.c.course["language"]),
                                "id": q["id"], "level": e.get("level", q["level"]), "kt": q["kts"][0], "q": q["q"], "ok": e["right"], "yours": e.get("given") or [], "right": st.solution(q), "why": q["why"], "type": q["type"],
                                "took": b if b != q["kts"][0] else e["picked"] if e.get("picked") in s.kts and not e["right"] else None})
        chance = lambda kts, i: round(kts[i].proficiency(day), 2) if i in kts else 0
        bad = [i for i, ok in rows.items() if not ok]
        pages = list(dict.fromkeys(tuple(w) for i in bad for w in [_page(s, i)] if w))
        every = [e for p in done[name].values() for e in p]
        full = len(done[name]) == len(x["parts"])
        return {"exam": name, "key": k, "kind": x["kind"], "part": part, "parts": len(x["parts"]), "right": sum(e["right"] for e in lines), "of": len(lines),
                "day": date.fromordinal(day).isoformat(), "rows": [{"kt": i, "before": chance(before, i), "after": chance(after, i), "ok": ok} for i, ok in rows.items()], "answers": answers,
                "read": {"pages": [list(p) for p in pages], "minutes": max(1, round(len(pages) * .6)) if pages else 0},
                "total": {"right": sum(e["right"] for e in every), "of": len(every)} if full and len(x["parts"]) > 1 else None,
                "pass": s.c.guide.get("pass") if full and k == "mock" else None}


def _page(s, k):
    for cid, x in s.c.classes.items():
        for n, t in enumerate((t for ch in x["chapters"] for t in ch["topics"]), 1):
            if k in t.get("kt", []):
                return cid, n
