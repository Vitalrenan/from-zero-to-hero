"""The mastery formula: from the saved history to what the student knows today.

- One KT = one piece of knowledge that can be tested alone.
- Days are whole numbers (date.toordinal). A new study day starts at 4 a.m.
- Nothing here writes a file. The same history always gives the same result.
"""
from datetime import date, datetime, timedelta
from math import exp, log, log2
from statistics import median

RIGHT = {"easy": 1.34, "medium": 1.50, "hard": 1.67}      # ln((1 - slip) / guess)
WRONG = {"easy": -2.71, "medium": -2.08, "hard": -1.45}   # ln(slip / (1 - guess))
LEVEL = {"e": "easy", "m": "medium", "h": "hard"}
FRESH = .80          # recall under this: time for a review
SURE = .95           # score needed for "mastered"
WEAK = .50           # recall under this: look at the base first
WORDS_A_MINUTE = 238
THINK = {"page": 0, "easy": 5, "medium": 15, "hard": 30, "diagram": 10}    # seconds


class KT:
    """What we know about one student and one KT."""

    def __init__(self, page_read=True):
        self.score = .30 if page_read else .20
        self.half_life, self.right_days, self.wait = 3, 0, 1
        self.levels, self.today = set(), []
        self.last_day = self.since = self.mastered = self.exam = None
        self.answered = self.last_wrong = False
        self.easy_first = not page_read
        self.wrong_days, self.confused = 0, {}

    # what it knows

    def recall(self, day):
        """What is probably still remembered on this day."""
        if self.last_day is None or self.score <= .20:
            return self.score
        return .20 + (self.score - .20) * 2 ** (-(day - self.last_day) / self.half_life)

    def status(self, day):
        if not self.answered:
            return "new"
        if self.mastered:
            return "refresh" if self.last_wrong or self.recall(day) < FRESH else "mastered"
        return "almost" if self.right_days >= 2 else "learning"

    def next_levels(self, day):
        """Which questions to ask in the daily review."""
        new = [x for x in ("medium", "hard") if x not in self.levels] or ["hard", "medium"]
        both = new + [x for x in ("medium", "hard") if x not in new]
        if self.mastered:
            return [both[day % 2]]
        if self.right_days >= 2:
            return ["medium", "hard", both[0]]                              # final check
        if self.easy_first or self.recall(day) < .35:
            return ["easy", "medium"]                                       # weak: start gently
        return ["medium"] if self.recall(day) < WEAK else [both[0]]

    # what happens to it

    def read(self, day, pace="normal"):
        """The page was open. It only counts before the first answer."""
        if self.answered:
            return
        if pace != "fast":
            self.score = max(self.score, .30)
        self.easy_first = pace != "normal"
        self.last_day = day
        self.since = day if self.since is None else self.since

    def answer(self, day, level, right, pace="normal", place="review"):
        points = (RIGHT if right else WRONG)[level]
        if pace == "fast":
            points /= 3 if right else 2
        if place == "class":
            points /= 2
        self._move(day, points)
        self.answered = True
        self.since = day if self.since is None else self.since
        if place == "class":                                                # never changes right days
            self._plan(day)
            return
        if right and pace != "fast":
            self.levels.add(level)
        self.easy_first = False
        self.today.append((level, right, pace))

    def touch(self, day, points):
        """A sign from a question about another KT: moves the score, never the right days."""
        self._move(day, points)
        if not self.today:
            self._plan(day)

    def end_day(self, day):
        t = self.today
        if not t:
            return
        need = 3 if self.right_days == 2 and not self.mastered else 1
        self.last_wrong = not all(x[1] for x in t)
        if self.last_wrong:
            self.right_days = max(0, self.right_days - 1)
            self.half_life = max(2, self.half_life / 2)
            self.wrong_days += 1
        elif len(t) >= need and any(x[0] != "easy" for x in t) and all(x[2] != "fast" for x in t):
            self.right_days += 1
            slow = any(x[2] == "slow" for x in t)
            self.half_life *= 1 + (.5 if slow else 1) * min(1, (day - self.since) / self.wait)
        self.since, self.today = day, []
        self._plan(day)
        if self.score >= SURE and self.right_days >= 3 and {"medium", "hard"} <= self.levels:
            if not self.mastered:
                self.wrong_days = 0
            self.mastered = self.mastered or day

    def _move(self, day, points):
        if not self.today:
            self.score = self.recall(day)
        p = 1 / (1 + exp(-(log(self.score / (1 - self.score)) + points)))
        self.score = min(.98, max(.02, p + (1 - p) * .10))                  # feedback teaches a little

    def _plan(self, day):
        """The next review is on the day when recall falls to 80%."""
        self.last_day = day
        days = 0 if self.score <= FRESH else self.half_life * log2((self.score - .20) / (FRESH - .20))
        self.wait = min(60, max(1, round(days)))


class Speed:
    """After 20 pages the expected times follow the student, not an average reader."""

    def __init__(self):
        self.pages = []

    def factor(self):
        return min(3, max(.5, median(self.pages[-60:]))) if len(self.pages) >= 20 else 1

    def pace(self, seconds, expected):
        expected *= self.factor()
        return "fast" if seconds < min(10, .3 * expected) else "slow" if seconds > 2.5 * expected else "normal"

    def page(self, seconds, expected):
        pace = self.pace(seconds, expected)
        if pace != "fast":
            self.pages.append(seconds / expected)
        return pace


def expected_seconds(words, kind="page", diagram=False):
    """Always for the average reader. `Speed` corrects it for this student."""
    return round(words / WORDS_A_MINUTE * 60 + THINK[kind] + (THINK["diagram"] if diagram else 0))


def study_day(at):
    return (datetime.fromisoformat(at) - timedelta(hours=4)).toordinal()


def replay(history, void=None, until=None):
    """All KTs after all saved lines. `void` = {question: time}: answers up to then do not count."""
    kts, speed, day = {}, Speed(), None

    def close():
        for x in kts.values():
            x.end_day(day)

    for e in sorted(history, key=lambda e: e["at"]):
        d = study_day(e["at"])
        if until is not None and d > until:
            break
        if d != day:
            close()
            day = d
        if e["type"] == "page":
            pace = speed.page(e["seconds"], e["expected"])
            for k in e.get("kts") or [e["topic"]]:
                kts.setdefault(k, KT(pace != "fast")).read(day, pace)
        elif e["type"] == "answer" and e["place"] != "again":
            q = e["question"]
            if void and e["at"] <= void.get(q, ""):
                continue
            _answer(kts, day, e, speed.pace(e["seconds"], e["expected"]))
    close()
    return kts


def blamed(e, kts):
    """The KT that a wrong answer belongs to. In a question that mixes KTs it is the one behind the option."""
    main, picked = e["question"].rsplit("-", 1)[0], e.get("picked") or "self"
    return picked if any(k != main for k in e.get("kts", [])) and picked in kts else main


def _answer(kts, day, e, pace):
    main, tail = e["question"].rsplit("-", 1)
    level, place, right = LEVEL[tail[0]], e["place"], e["right"]
    others = [k for k in e.get("kts", []) if k != main]                     # a question that mixes KTs
    half = 1 / 2 / (2 if place == "class" else 1)
    if right:
        blame = main
        for k in others:
            if k in kts:
                kts[k].touch(day, RIGHT[level] * half / (3 if pace == "fast" else 1))
    else:
        picked = e.get("picked") or "self"
        blame = blamed(e, kts)
        if not others and picked not in ("self", main):
            x = kts.setdefault(main, KT(False))
            x.confused[picked] = x.confused.get(picked, 0) + 1
            if picked in kts:
                kts[picked].touch(day, WRONG[level] * half / (2 if pace == "fast" else 1))
    x = kts.setdefault(blame, KT(False))
    x.answer(day, level, right, pace, place)
    if place == "exam":
        same = x.exam and x.exam[0] == e.get("exam")
        x.exam = (e.get("exam"), right and (x.exam[1] if same else True))


# what the pages, the reviews and Claude ask

def next_days(kts, exam_day=None):
    """The next review day of every started KT. Before an exam every mastered KT comes back once."""
    days = {k: x.last_day + x.wait for k, x in kts.items() if x.last_day is not None}
    if exam_day:
        first = exam_day - 14
        late = [k for k in days if kts[k].mastered and kts[k].last_day < first and days[k] >= exam_day]
        for i, k in enumerate(late):
            days[k] = first + i * 13 // len(late)
    return days


def review(kts, day, goal, exam_day=None):
    """The questions of today: [(kt, levels)]. First what the student is about to forget."""
    due = [k for k, d in next_days(kts, exam_day).items() if d <= day]
    out, asked = [], 0
    for k in sorted(due, key=lambda k: kts[k].recall(day)):
        levels = kts[k].next_levels(day)
        if asked + len(levels) > goal:
            break
        out.append((k, levels))
        asked += len(levels)
    return out


def room_for_a_class(questions_today, goal):
    return questions_today <= .7 * goal


def cause(k, kts, needs, day):
    """The real cause: wrong on 2 different days, and a KT that it needs is weak -> this KT."""
    x = kts.get(k)
    if not x or x.wrong_days < 2:
        return None
    weak = {n: kts[n].recall(day) if n in kts else 0 for n in needs.get(k, ())}
    weak = {n: r for n, r in weak.items() if r < WEAK}
    return min(weak, key=weak.get) if weak else None


def mastery(kts, order, day, exam_day=None):
    """The content of mastery.json. `order` = all KT ids of the course."""
    days = next_days(kts, exam_day)
    iso = lambda d: date.fromordinal(d).isoformat()
    out = {}
    for k in order:
        x = kts.get(k)
        if not x or not x.answered:
            out[k] = {"status": "new", "score": 0, "recall": 0, "right_days": 0, "next": iso(days[k]) if k in days else None}
            continue
        out[k] = {"status": x.status(day), "score": round(x.score, 2), "recall": round(x.recall(day), 2),
                  "right_days": min(3, x.right_days), "next": iso(max(day, days[k])),
                  "exam": None if x.exam is None else "right" if x.exam[1] else "wrong", "confused_with": x.confused}
    done = sum(v["status"] in ("mastered", "refresh") for v in out.values())
    return {"day": iso(day), "mastered": done, "of": len(out),
            "average": round(sum(v["recall"] for v in out.values()) / max(1, len(out)), 2), "kts": out}
