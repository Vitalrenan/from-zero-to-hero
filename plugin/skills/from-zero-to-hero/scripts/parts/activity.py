"""The time of study: one visit for every page or question that the student looks at, with its pauses. Only completed pages and graded
answers enter `engine.replay`.

  progress/activity.json      the sessions of today. Every message of a page writes this file again, so it has to be small
  progress/activity.jsonl     the sessions of the days before, one line each. Nothing changes there any more
"""
import json
import re

from . import engine
from .files import BLOCKS, _at, _number

KINDS = ("reading", "answer", "feedback", "lesson")
STATES = ("start", "pause", "resume", "finish", "complete")


def valid_id(s):
    return isinstance(s, str) and re.fullmatch(r"[A-Za-z0-9_-]{8,80}", s)


def timing(data):
    if not isinstance(data, dict) or not all(valid_id(data.get(k)) for k in ("attemptId", "sessionId")):
        return {}
    if not engine.instant(data.get("startedAt")):
        return {}
    out = {k: data[k] for k in ("sessionId", "attemptId", "startedAt")}
    for k in ("elapsed", "active"):
        v = data.get(k)
        if type(v) not in (int, float) or not 0 <= v <= 31536000:
            return {}
        out[k] = round(v, 2)
    out["active"] = min(out["elapsed"], out["active"])
    if type(data.get("focus")) in (int, float) and data["focus"] > 0:       # the part of it that belongs to a focus block
        out["focus"] = round(min(out["active"], data["focus"]), 2)
    if engine.instant(data.get("answeredAt")):
        out["answeredAt"] = data["answeredAt"]
    return out


def activity(s, data):
    row = timing(data)
    kind, state, seq = data.get("kind"), data.get("state"), data.get("seq")
    if not row or kind not in KINDS or state not in STATES or type(seq) is not int:
        return {}
    cid, n, qid = data.get("class"), data.get("page"), data.get("question")
    cls = s.c.classes.get(cid) if isinstance(cid, str) else None
    q = s.c.questions.get(qid) if isinstance(qid, str) else None
    if cls:
        row["class"] = cid
        topics = [t for ch in cls["chapters"] for t in ch["topics"]]
        if type(n) is int and 0 < n <= len(topics):
            t = topics[n - 1]
            row.update(page=n, kts=t.get("kt") or t.get("uses", []))
    if q:
        row.update(question=qid, kts=q["kts"], level=q["level"])
    if data.get("place") in ("class", "review", "exam", "again", "gym"):
        row["place"] = data["place"]
    if data.get("place") == "gym" and not q and data.get("kt") in s.kts:    # the material in the gym: it is no page of a class
        row["kts"] = [data["kt"]]
    elif not q and not cls:
        return {}
    sessions = _today(s)
    session = sessions.setdefault(row["sessionId"], {"visits": {}, "course": s.folder.name})
    visits = session["visits"]
    prev = visits.get(row["attemptId"], {})
    if seq <= prev.get("seq", -1):
        return {}
    if data.get("assisted") is True or prev.get("assisted"):                # the help was open: also after a reload, and in another window
        row["assisted"] = True
    events = data.get("events")
    if isinstance(events, list):
        row["events"] = [{"at": e["at"], "reason": e["reason"]} for e in events if isinstance(e, dict)
                         and engine.instant(e.get("at")) and e.get("reason") in
                         ("blur", "hidden", "idle", "leave", "resume", "manual", "confirmed")]
    row.update(kind=kind, seq=seq, state=state, at=s.clock().astimezone().isoformat())
    visits[row["attemptId"]] = row
    ordered = sorted(visits.values(), key=lambda v: (engine.instant(v["startedAt"]), v["at"]))
    last = ordered[-1]
    session.update(startedAt=ordered[0]["startedAt"], last=last["attemptId"], state=last["state"],
                   active=round(sum(v["active"] for v in ordered), 2),
                   elapsed=round(sum(v["elapsed"] for v in ordered), 2))
    if last["state"] in ("finish", "complete"):
        session["endedAt"] = last["at"]
    else:
        session.pop("endedAt", None)
    if type(data.get("plannedSeconds")) is int and data["plannedSeconds"] in BLOCKS:
        session["plannedSeconds"] = data["plannedSeconds"]
    _keep(s, sessions)
    return {}


def checks(history, void):
    """The KTs whose pages were read much faster or much slower than this student reads: one question shows what stayed. An independent success
    clears the flag, and then a look back at the same page raises no new doubt. Before 5 pages nobody knows how the student reads: then only a page
    that was hardly looked at counts, and never a slow one."""
    speed, groups, pending, seen, known = engine.Speed(), {}, set(), set(), set()
    for e in history:
        if e["type"] == "page":
            read, expected, kts, place = e["seconds"], e["expected"], e.get("kts") or [e["topic"]], (e.get("class"), e.get("page"))
            if e.get("attemptId"):
                for k in kts:
                    if k in known and (place in seen or k in seen):
                        continue
                    key = (e["class"], k)
                    pages = groups.setdefault(key, {})
                    pages[e["page"]] = max(pages.get(e["page"], (0, 0)), (read, expected * speed.factor(5)))     # a short look back is no new reading
                    total, target = map(sum, zip(*pages.values()))
                    if total < .30 * target or total > 2.50 * target and len(speed.pages) >= 5:
                        pending.add(k)
                    else:
                        pending.discard(k)
            seen.update([place] if e.get("class") else kts)                 # the first courses did not write the class
            speed.page(read, expected)
        elif engine.independent(e, void) and not e["right"]:
            known.discard(e["question"].rsplit("-", 1)[0])
        elif engine.independent(e, void):
            k = e["question"].rsplit("-", 1)[0]
            known.add(k)
            pending.discard(k)
            groups = {key: pages for key, pages in groups.items() if key[1] != k}
    return pending


# the two files

def _keep(s, sessions):
    """The sessions of the days before go to the other file: first there, then away from here, so nothing is lost in between."""
    over = [k for k, x in sessions.items() if all(engine.study_day(v["at"]) < s.today for v in x["visits"].values())]
    if over:
        s._append(s.progress / "activity.jsonl", [{"session": k, **sessions[k]} for k in over])
        for k in over:
            del sessions[k]
    s._save("activity.json", sessions)
    s.visits["activity.json"] = _stamp(s, "activity.json"), sessions


def _stamp(s, name):
    try:
        x = (s.progress / name).stat()
        return x.st_mtime_ns, x.st_size
    except OSError:
        return None


def _file(s, name, read):
    """What is in this file. It is read again only when somebody changed it."""
    now = _stamp(s, name)
    if now is None:
        return {}
    if s.visits.get(name, (None,))[0] != now:
        s.visits[name] = now, read(s.progress / name)
    return s.visits[name][1]


def _clean(x):
    """A session without the visits that nobody can use, or None."""
    visits = x.get("visits") if isinstance(x, dict) else None
    good = {k: v for k, v in visits.items() if isinstance(v, dict) and v.get("attemptId") == k and v.get("kind") in KINDS and v.get("state") in STATES
            and type(v.get("seq")) is int and _at(v.get("at")) and engine.instant(v.get("startedAt")) and all(_number(v.get(n, 0)) for n in ("active", "elapsed", "focus"))
            and "active" in v} if isinstance(visits, dict) else {}
    return {**x, "visits": good} if good else None


def _whole(path):
    try:
        data = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        data = None
    if not isinstance(data, dict):                                          # damaged. It is kept, and the course opens without these minutes
        path.replace(path.with_name("activity-damaged.json"))
        return {}
    return {k: good for k, x in data.items() if (good := _clean(x))}


def _lines(path):
    out = {}
    for line in path.read_text("utf-8", errors="replace").split("\n"):
        try:
            x = json.loads(line) if line.strip() else None
        except ValueError:
            continue
        if (good := _clean(x)) and valid_id(k := good.pop("session", None)):
            out[k] = _both(out.get(k), good)
    return out


def _both(old, new):
    """A session that went on after its day: the later state of every visit."""
    return {**old, **new, "visits": {**old["visits"], **new["visits"]}} if old else new


def _today(s):
    return _file(s, "activity.json", _whole)


def load(s):
    """{session: {"visits": {attempt: visit}, …}} since the first day."""
    out = dict(_file(s, "activity.jsonl", _lines))
    for k, x in _today(s).items():
        out[k] = _both(out.get(k), x)
    return out


# questions about today

def _visits(s):
    return [v for x in _today(s).values() for v in x["visits"].values() if engine.study_day(v["at"]) == s.today]


def seconds(s, cid, n, attempt):
    """How long this page was open before this visit: the student went back, or loaded the page again."""
    return sum(v["active"] for v in _visits(s) if v["kind"] == "reading" and v.get("class") == cid and v.get("page") == n and v["attemptId"] != attempt)


def helped(s, qid):
    """The page with the explanation was opened while this question was on the screen."""
    return any(v.get("assisted") and v.get("question") == qid for v in _visits(s))


def totals(s):
    """Combine partial visits with completed events once, across sessions."""
    visits = {v["attemptId"]: v for session in load(s).values() for v in session["visits"].values()}
    for i, e in enumerate(s.c.history):
        key = e["attemptId"] if valid_id(e.get("attemptId")) else i
        prior = visits.get(key, {})
        # Exam visits already measure each stint separately.
        if e.get("place") == "exam" and key in visits:
            continue
        visits[key] = {**prior, **e, "active": e.get("active", e["seconds"]),
                       "kind": "reading" if e["type"] == "page" else "answer"}
    lessons = {}
    for v in visits.values():
        if cid := v.get("class"):
            row = lessons.setdefault(cid, dict(reading=0, answer=0, feedback=0, lesson=0, active=0, expected=0))
            row[v["kind"]] += v["active"]
            row["active"] += v["active"]
            row["expected"] += v.get("expected", 0)
    return lessons, list(visits.values())
