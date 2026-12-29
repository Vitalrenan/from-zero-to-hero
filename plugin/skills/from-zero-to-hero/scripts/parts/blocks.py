"""Focus blocks: 5, 7 or 12 minutes of study, and a short break after them.

A block is a part of the day and never changes its goal. Only the page knows when its window is hidden or when the student stops, so the page
counts the seconds. This file keeps them: never less than before, with every interruption and the longest time without one. What is not studied
does not count, neither an interruption nor a break.

  progress/open-block.json    the block that is open. Every message of a page writes it again, so a closed window loses nothing
  progress/blocks.jsonl       one line for every block that is over
"""
from datetime import datetime, timedelta
from statistics import median
from uuid import uuid4

from . import activity, engine, study as st
from .files import BLOCKS, MINUTES

SHORT = 10                                                                  # seconds. A shorter stop is only the way to the next page
SILENT = 45                                                                 # an open page writes every 15 seconds. Nothing for so long: it was closed
MOST = 3600                                                                 # seconds after the end of the block, at most
LAST = 20                                                                   # so many pages or answers show how fast the student is now
WHY = ("blur", "hidden", "idle", "leave", "manual")


def moment(at):
    return datetime.fromisoformat(at).astimezone()


def between(a, b):
    """Seconds from a to b. A clock that goes back gives 0."""
    return max(0, (moment(b) - moment(a)).total_seconds())


def last(b):
    """The last moment of study in the open block."""
    return b["paused"]["at"] if b["paused"] else b["seen"]


# what the pages say

def change(s, d):
    """{"do": "start", "seconds"}, {"do": "go" | "stop" | "end", "id", "active", …}, or {"do": "last"} for the page after a block."""
    with s.lock:
        s.load()
        do, b = d.get("do"), s.c.open_block
        if do == "last":
            return summary(s)
        if do == "start":
            start(s, d.get("seconds"))
        elif do not in ("go", "stop", "end"):
            raise st.Wrong("nothing to do")
        elif b and d.get("id") == b["id"]:                                  # else: it was closed in another window
            tell(s, b, d)
            if do == "end":
                return {"open": None, "kept": finish(s)}
            _keep(s, b)
        return {"open": shown(s)}


def start(s, planned):
    if type(planned) is not int or planned not in BLOCKS:
        raise st.Wrong("no such block")
    finish(s)
    at = s._at()
    _keep(s, {"id": uuid4().hex[:12], "planned": planned, "start": at, "seen": at, "active": 0, "run": 0, "longest": 0, "pauses": [], "paused": None,
              "place": None, "sessions": [], "tab": None, "seq": 0})


def tell(s, b, d):
    """go = the student studies, stop = they do not. `tab` is the page that says it: two windows of the course can be open."""
    now, before, active, place = s._at(), b["active"], d.get("active"), d.get("place")
    if type(active) in (int, float) and active >= 0:
        b["active"] = max(before, min(active, b["planned"] + MOST))
    if isinstance(place, dict):
        page = place.get("page")
        if isinstance(place.get("class"), str) and place["class"] in s.c.classes:
            b["place"] = {"class": place["class"], "page": page if type(page) is int and 0 < page < 1000 else 1}
        elif place.get("review") is True or place.get("gym") is True:
            b["place"] = {"review": True} if place.get("review") is True else {"gym": True}
    if activity.valid_id(d.get("session")) and d["session"] not in b["sessions"]:
        b["sessions"] = [*b["sessions"], d["session"]][-50:]
    tab, seq = str(d.get("tab")), d.get("seq") if type(d.get("seq")) is int else 0
    if tab == b["tab"] and seq <= b["seq"]:                                 # two messages of one page can arrive in the other order
        return
    gone = between(last(b), now) - (b["active"] - before)                   # what was studied in between is no pause
    if d["do"] == "go":
        if gone >= (SHORT if b["paused"] else SILENT):
            b["pauses"].append({"at": last(b), "why": b["paused"]["why"] if b["paused"] else "leave", "seconds": round(gone), "after": round(before)})
            b["longest"], b["run"] = max(b["longest"], before - b["run"]), before
        b.update(paused=None, seen=now, tab=tab, seq=seq)
    elif d["do"] == "stop":
        if tab != b["tab"]:                                                 # the other window goes on
            return
        if not b["paused"]:
            ago = d.get("ago") if type(d.get("ago")) in (int, float) and d["ago"] >= 0 else 0  # the computer slept: it stopped before
            at = datetime.fromisoformat(now) - timedelta(seconds=min(ago, between(b["seen"], now)))
            b["paused"] = {"at": at.isoformat(timespec="seconds"), "why": d.get("why") if d.get("why") in WHY else "leave"}
        b.update(seen=now, seq=seq)
    elif not b["paused"] and gone < SILENT:
        b["seen"] = now


def finish(s):
    """The open block is over. The seconds after its time stand apart, so 7 minutes are always 420 seconds. False: only opened and closed again."""
    b = s.c.open_block
    if not b:
        return False
    total = round(b["active"])
    if total >= SHORT and all(x["id"] != b["id"] for x in s.c.blocks[-5:]):
        s._add("blocks.jsonl", {
            "id": b["id"], "planned": b["planned"], "start": b["start"], "end": last(b), "active": min(total, b["planned"]), "extra": max(0, total - b["planned"]),
            "longest": round(max(b["longest"], b["active"] - b["run"])), "pauses": b["pauses"], "how": "done" if total >= b["planned"] else "left",
            "place": b["place"], "sessions": b["sessions"]})
    path = s.progress / "open-block.json"
    path.unlink(missing_ok=True)
    s.c.open_block = {}
    s.seen.pop(path, None)
    return total >= SHORT


def tidy(s):
    """Nobody came back to the block on the day when it started."""
    b = s.c.open_block
    if b and engine.study_day(last(b)) != s.today and between(last(b), s._at()) > 1800:
        finish(s)


def _keep(s, b):
    s._save("open-block.json", b)
    path = s.progress / "open-block.json"
    s.c.open_block = b
    s.seen[path] = (path.stat().st_mtime_ns, path.stat().st_size)


# what the pages show

def counted(s, visits):
    """The time of study, every second once: the blocks, and what the student did outside of them. `focus` = the part of a visit inside a block."""
    out = [{"at": x["end"], "active": x["active"] + x["extra"]} for x in s.c.blocks]
    if s.c.open_block:
        out.append({"at": last(s.c.open_block), "active": s.c.open_block["active"]})
    return out + [{"at": v["at"], "active": max(0, (v["active"] if "active" in v else v["seconds"]) - v.get("focus", 0))} for v in visits]


def rhythm(history, kind):
    """How long this student needs, compared with an average reader. Too few pages or answers: like the average."""
    some = [e["seconds"] / e["expected"] for e in history if e["type"] == kind and e["expected"] and e.get("place") != "again"][-LAST:]
    return min(3, max(.5, median(some))) if len(some) >= 5 else 1


def steps(s, due, cid):
    """What comes next and the seconds for it: the review, then the pages that are not read yet, each with its exercises."""
    read, solve = rhythm(s.c.history, "page"), rhythm(s.c.history, "answer")
    ask = lambda q: ("questions", st.seconds_for(q) * solve + engine.expected_seconds(st.words(q["why"])) * read)
    out = [ask(q) for q in due]
    if cid:
        done = max((e["page"] for e in s.c.history if e["type"] == "page" and e.get("class") == cid and type(e.get("page")) is int), default=0)
        for t in [t for ch in s.c.classes[cid]["chapters"] for t in ch["topics"]][done:]:
            out.append(("pages", st.page_seconds(t) * read))
            out += [("exercises", ask(s.c.questions[q])[1]) for q in t.get("exercise", ()) if q in s.c.questions]
    return out


def fits(some, seconds):
    """How much of it fits. The rest waits: nothing is left out in the middle."""
    out = {"questions": 0, "pages": 0, "exercises": 0}
    for kind, need in some:
        if need > seconds:
            break
        seconds -= need
        out[kind] += 1
    return out


def shown(s):
    b = s.c.open_block
    return {"id": b["id"], "planned": b["planned"], "active": round(b["active"], 1), "away": round(between(last(b), s._at())), "place": b["place"]} if b else None


def view(s, time, due, cid, done, gym=0):
    """For the pages. time = `counted`, due = the questions of today, cid = the next class, if it is written, done = the classes that were read,
    gym = how many KTs are in the gym today: the way on when nothing else is left."""
    goal = {v: k for k, v in MINUTES.items()}[s.settings["goal"]]
    today = int(sum(x["active"] for x in time if engine.study_day(x["at"]) == s.today) / 60 + .5)
    left, open_ = max(0, goal - today), shown(s)
    before = open_["planned"] if open_ else s.c.blocks[-1]["planned"] if s.c.blocks else None
    suggest = before
    if before and today and left and before > left * 60:                    # the rest of the goal is shorter than the block of last time
        suggest = max((x for x in BLOCKS if x <= left * 60), default=min(BLOCKS))
    some, to = steps(s, due, cid), "review" if due else cid or ("gym" if gym else None)
    if open_:
        place = open_["place"] or {}
        cls = place.get("class")
        open_["to"] = cls if cls and cls not in done and s.ready(cls) else "gym" if gym and place.get("gym") else to      # it goes on where it stopped
    return {"open": open_, "last": before, "suggest": suggest, "goal": goal, "today": today, "left": left, "to": to,
            "lengths": [{"seconds": n, "rest": rest, **fits(some, n)} for n, rest in BLOCKS.items()]}


def summary(s):
    """The last block of today: what was done in it, what is mastered since then, and the ideas that come back."""
    b = next((x for x in reversed(s.c.blocks) if engine.study_day(x["end"]) == s.today), None)
    if not b:
        return {}
    first, end = moment(b["start"]), moment(b["end"])
    mine = [i for i, e in enumerate(s.c.history) if e.get("place") != "exam" and first <= moment(e["at"]) <= end]
    some = [s.c.history[i] for i in mine]
    answers = [e for e in some if e["type"] == "answer" and e["place"] != "again"]
    kts = [k for e in some for k in (e.get("kts") or [e["topic"]] if e["type"] == "page" else [e["question"].rsplit("-", 1)[0]])]
    before, now = engine.replay(s.c.history[:mine[0]], st.void_answers(s.c.marks)) if mine else {}, s.replay()
    cls = s.c.classes.get((b["place"] or {}).get("class"))
    return {**{k: b[k] for k in ("id", "planned", "active", "extra", "longest", "pauses", "how", "place")}, "rest": BLOCKS[b["planned"]], "ago": round(between(b["end"], s._at())),
            "pages": len({(e.get("class"), e.get("page"), e["topic"]) for e in some if e["type"] == "page"}), "questions": len(answers), "right": sum(e["right"] for e in answers),
            "of": sum(len(ch["topics"]) for ch in cls["chapters"]) if cls else None, "kts": [k for k in dict.fromkeys(kts) if k in s.kts],
            "won": [k for k in dict.fromkeys(kts) if k in s.kts and k in now and now[k].mastered and not (k in before and before[k].mastered)]}
