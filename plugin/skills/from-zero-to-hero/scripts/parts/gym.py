"""The gym: the concepts that need a second look, one after the other. What went wrong, what nobody asked for days, the weak base under an error,
and a page that was read in a hurry.

Nothing is saved about the gym itself. Who trains, and where a training stands, follows from the answers: a page that is closed in the middle
loses nothing, and a course from before has its gym at once. An answer from here has `"gym": true` in its line, and it is one of three:

  test       the day of the concept has come: the same questions as in the review of today, and the answer counts there
  check      one question without help at another time: half weight, like an exercise in a class
  training   after the material, `assisted`: it prepares the next review, and moves no level, no date and no proficiency
"""
from collections import Counter
from datetime import date
from functools import cached_property

from . import activity, engine, study as st

MOST = 5                                                                    # concepts on one day: enough for about 10 minutes
LATE = 2                                                                    # so many days after its review a concept is perhaps forgotten
ENOUGH = 2                                                                  # right answers of practice after an error
TRIES = 4                                                                   # answers of training about one concept on one day
LEVELS = ("easy", "medium", "hard")
NEXT = ("test", "train", "check")                                           # what a concept can wait for. Else it is over for today: done, later, none


def main(e):
    return e["question"].rsplit("-", 1)[0]


def level_of(e):
    return e.get("level") or engine.LEVEL[e["question"].rsplit("-", 1)[1][0]]


def errors(history, void):
    """{kt: (the wrong answer, the right ones of practice since then)} for every KT whose last word was an error. Over it is after a right answer in
    a review or an exam, or after enough practice. An exercise that was solved at the second try was no error."""
    out = {}
    for e in engine.in_order(history):
        if e["type"] != "answer" or not engine.counts(e, void):
            continue
        k = main(e)
        if e["place"] == "again":
            for x in [x for x, (first, _) in out.items() if e["right"] and first["place"] == "class" and first["question"] == e["question"]]:
                del out[x]
        elif not e["right"]:
            if engine.independent(e, void):
                out[engine.blamed(e, e.get("kts", []))] = e, 0
        elif k in out:
            first, n = out.pop(k)
            if n + 1 < ENOUGH and (e["place"] == "class" or e.get("assisted")):
                out[k] = first, n + 1
    return out


class Gym:
    """The gym at this moment, for one message of a page. kts = what the engine says now."""

    def __init__(self, s, kts):
        self.s, self.kts, self.void, self.now, self.steps = s, kts, st.void_answers(s.c.marks), s.facts(), {}
        self.errors = errors(s.c.history, self.void)
        self.open = {k: rest for k, *rest in s.left(s.due())}               # what the review of today can still ask
        self.mine = [e for e in s.c.history if e.get("gym") and e["type"] == "answer" and engine.study_day(e["at"]) == s.today]
        self.days = engine.next_days(kts, s.exam_day)

    def chance(self, k):
        return round(self.kts[k].proficiency(self.s.today), 2)

    def wait(self, k):
        """The days until the next review."""
        return 0 if k in self.open else max(0, self.days.get(k, self.s.today) - self.s.today)

    # who trains, and with what

    def wanted(self):
        """{kt: (why, the concept that it holds up)}, the most urgent first.

        base    it is weak, and a concept that needs it went wrong on 2 days: it stands right before that one
        wrong   see `errors`. Today's errors first
        old     its review is late: perhaps it is forgotten
        check   its page was read in a hurry or for very long, or an error with many ideas did not say which one it was"""
        s, out, read = self.s, {}, self.now.read & set(self.s.kts)
        needs = {k: [n for n in s.kts[k]["needs"] if n in read] for k in read}
        for k in sorted(read & set(self.errors), key=lambda k: (-engine.study_day(self.errors[k][0]["at"]), self.chance(k), k)):
            if base := engine.cause(k, self.kts, needs, s.today):
                out.setdefault(base, ("wrong" if base in self.errors else "base", k))
            out.setdefault(k, ("wrong", None))
        before = engine.next_days(s.yesterday()[0], s.exam_day)
        late = {k for k in read & set(self.open) if s.today - before[k] >= LATE}
        doubt = activity.checks(s.c.history, self.void) | {k for k, x in self.now.levels.items() if x.doubt}
        for why, some in (("old", late), ("check", doubt & read)):
            for k in sorted(some, key=lambda k: (self.chance(k), k)):
                out.setdefault(k, (why, None))
        return out

    def step(self, k):
        """(what comes now, the questions for it). An open review comes first, because after the material it would prove nothing."""
        if k not in self.steps:
            self.steps[k] = self._step(k)
        return self.steps[k]

    def _step(self, k):
        s, level = self.s, self.level(k)
        if k in self.open and (row := s.row(k, *self.open[k], self.now)):
            return "test", [q for _, q in row]
        if k in self.errors:
            tries = self.training(k)
            q = self.exercise(k, level, tries) if len(tries) < TRIES else None
            return ("train", [q]) if q else ("later", [])
        if any(main(e) == k for e in self.mine):
            return "done", []
        q = s.pick(k, level, self.now.read, self.now.asked | s.spared(()), prefer_new=True)
        return ("check", [q]) if q else ("none", [])

    def level(self, k):
        x = self.now.levels.get(k, engine.Difficulty())
        return "easy" if x.doubt else x.level

    def training(self, k):
        """The answers of today's training of this concept."""
        return [e for e in self.mine if main(e) == k and e["place"] == "class" and e.get("assisted")]

    def exercise(self, k, level, tries):
        """One level up after a right answer and one down after an error, as far as the level that went wrong. The level is more important than a new
        question, and the best question for the next review stays for it, as long as there is another one."""
        s, first = self.s, self.errors[k][0]
        most = max(1, LEVELS.index(level_of(first)))
        at = min(most, LEVELS.index(level))
        for e in tries:
            at = min(most, at + 1) if e["right"] else max(0, at - 1)
        used = self.now.asked | s.spared(())
        keep = s.pick(k, max(level, "medium", key=LEVELS.index), self.now.read, used)
        for want in sorted(range(3), key=lambda i: (i > most, abs(i - at))):
            for some in (used | {keep["id"]} if keep else used, used):
                q = s.pick(k, LEVELS[want], self.now.read, some)
                if q and q["level"] == LEVELS[want]:
                    return q
        return None

    def day(self):
        """({kt: why} for the concepts that wait for today, how many more there are, the concepts that are over for today)"""
        done = [k for k in dict.fromkeys(map(main, self.mine)) if k in self.s.kts and self.step(k)[0] not in NEXT]
        some = {k: x for k, x in self.wanted().items() if k not in done and self.step(k)[0] in NEXT}
        now = dict(list(some.items())[:max(0, MOST - len(done))])
        return now, len(some) - len(now), done

    def place(self, k):
        """What an answer from here is: (its place in the history, was it training)"""
        kind = self.step(k)[0]
        return "review" if kind == "test" else "class", kind in ("train", "later")

    # for the pages

    def short(self):
        some, rest, done = self.day()
        return {"n": len(some), "rest": rest, "done": len(done), "why": Counter(why for why, _ in some.values()), "kts": list(some)}

    def overview(self):
        """The first page: who trains today, what is over, and how much of the course the student remembers now."""
        s, (some, rest, done) = self.s, self.day()
        known = [k for k in s.kts if k in self.kts and self.kts[k].answered]
        n, least, most = engine.remembered([self.kts[k] for k in known], s.today)
        person = next((x.person for x in self.kts.values()), None)
        weakest = [] if some or done or not known else [min(known, key=self.chance)]
        return {"list": [{**self.about(k), "why": why, "for": other} for k, (why, other) in some.items()], "rest": rest,
                "done": [{"kt": k, **self.result(k)} for k in done], "curves": self.curves([*some, *done, *weakest]),
                "sure": {"n": n, "least": least, "most": most, "of": len(known)} if known else None, "fit": engine.check(person) if person else None}

    def about(self, k):
        """One line of the list. `day` = when it went wrong, or when the student saw it the last time. An error on a hard question says less."""
        kind, some = self.step(k)
        first = self.errors[k][0] if k in self.errors else None
        return {"kt": k, "now": self.chance(k), "step": kind, "n": len(some) if kind != "train" else ENOUGH - self.errors[k][1], "place": first and first["place"], "level": first and level_of(first),
                "day": date.fromordinal(engine.study_day(first["at"]) if first else self.kts[k].last_day).isoformat()}

    def concept(self, k):
        """One concept: the next question, or how it ended. The solution of an old error only comes when no answer without help is open."""
        kind, some = self.step(k)
        why, other = self.wanted().get(k, (None, None))
        return {**self.about(k), "why": why, "for": other, "question": st.public(some[0]) if some else None, "right": self.errors[k][1] if kind == "train" else 0,
                "error": self.error(k) if kind == "train" else None, "result": None if some else self.result(k), "curve": self.curves([k]).get(k), "today": self.short()}

    def error(self, k):
        """What went wrong: the question, both answers and the reason. Without them when an exam still needs the question, or when it is gone."""
        s, e = self.s, self.errors[k][0]
        q, other = s.c.questions.get(e["question"]), e.get("picked")
        out = {"day": date.fromordinal(engine.study_day(e["at"])).isoformat(), "place": e["place"]}
        if not q or q["id"] in self.now.kept:
            return out
        given = e["given"] if isinstance(e.get("given"), list) else []
        other = other if other in s.kts and other != k else None
        return {**out, "q": q["q"], "yours": [str(x) for x in given], "right": st.solution(q), "why": q["why"], "other": other,
                "compare": bool(other) and any({k, other} == set(x["kts"]) for x in s.c.compare)}

    @cached_property
    def before(self):
        """What was known when the first training of today began."""
        first = self.mine[0]
        now = engine.instant(first.get("recordedAt") or first["at"]) or self.s.clock().astimezone()
        i = next(i for i, e in enumerate(self.s.c.history) if e is first)
        return engine.replay(self.s.c.history[:i], self.void, now=now)

    def result(self, k):
        """How the training of today ended. free = the answers without help: only they move the proficiency, from `before` to `now`."""
        s, x, mine = self.s, self.kts[k], [e for e in self.mine if main(e) == k and e["place"] != "again"]
        free = [e["right"] for e in mine if engine.independent(e, self.void)]
        old = self.before.get(k) if free else None
        return {"now": self.chance(k), "before": round(old.proficiency(s.today), 2) if old else None, "free": free, "practice": [e["right"] for e in self.training(k)],
                "next": date.fromordinal(s.today + self.wait(k)).isoformat(), "hope": round(x.hope(s.today, max(1, self.wait(k))), 2),
                "won": bool(x.mastered and not (old or x).mastered), "later": self.step(k)[0] == "later"}

    def curves(self, some):
        """The curve of forgetting, with the day of the next review, and after an answer without help: where it would be without it.
        part = how much of this day of study is over, so the page knows the date of every moment."""
        s, now = self.s, self.s.clock().astimezone()
        out = engine.curves(s.c.history, some, s.today, self.void, now, ahead={k: min(60, max(7, self.wait(k) + 3)) for k in some})
        free = {main(e) for e in self.mine if engine.independent(e, self.void)} & set(some)
        before = self.before if free else {}
        for k, x in out.items():
            kt, wait = self.kts[k], self.wait(k)
            at = lambda kt, days: round(engine.shown(kt.known, kt._since(s.today) + days, kt.half_life, kt.person.shift), 3)
            x["review"], x["part"] = [wait, at(kt, wait)], round(((now.hour + now.minute / 60 - 4) % 24) / 24, 3)
            if k in free and k in before and before[k].last_day is not None:
                x["without"] = [[t, at(before[k], t)] for t, _ in x["next"]]
        return out


def show(s, d):
    """For the page of the gym: {} = who trains today, {"kt"} = this concept, {"curve": kt} = only its curve."""
    with s.lock:
        s.load()
        me, k = Gym(s, s.replay()), d.get("kt", d.get("curve"))
        if k is None:
            return me.overview()
        if not isinstance(k, str) or k not in s.kts or k not in me.now.read:
            raise st.Wrong("nothing to train")
        return me.concept(k) if "kt" in d else {"curve": me.curves([k]).get(k), "now": me.chance(k)}
