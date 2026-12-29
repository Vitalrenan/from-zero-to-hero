"""The mastery formula: from the saved history to what the student knows today.

- One KT = one piece of knowledge that can be tested alone.
- Days are whole numbers (date.toordinal). A new study day starts at 4 a.m.
- Nothing here writes a file. The same history always gives the same result.

Two numbers live side by side, and both follow the same answers:
- `score` decides: levels, days of review, mastered. It is careful, because a concept that is called mastered too early is lost.
- `known` is the proficiency that the student sees: how probable it is that they remember the concept now, without help. It has to be true: of
  100 concepts with 41% they should remember about 41. `Person` compares it with every answer and corrects it for this student.
"""
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from math import ceil, exp, log, log2, sqrt
from statistics import median

SLIP = {"easy": .05, "medium": .10, "hard": .20}          # wrong, although the student knows it
GUESS = {"easy": .25, "medium": .20, "hard": .15}         # right, although the student does not know it
RIGHT = {"easy": 1.34, "medium": 1.50, "hard": 1.67}      # ln((1 - slip) / guess)
WRONG = {"easy": -2.71, "medium": -2.08, "hard": -1.45}   # ln(slip / (1 - guess))
READ, OPENED = .55, .40                                   # proficiency after the page: read, or only opened
LEARNED = .10, .40                                        # the part of the gap that an explanation closes: after a right answer, after a wrong one
LEVEL = {"e": "easy", "m": "medium", "h": "hard"}
FRESH = .80          # recall under this: time for a review
SURE = .95           # score needed for "mastered"
WEAK = .50           # recall under this: look at the base first
WORDS_A_MINUTE = 238
THINK = {"page": 0, "easy": 5, "medium": 15, "hard": 30, "diagram": 10}    # seconds


@lru_cache(1 << 16)
def _time(text):
    """(datetime, its moment in UTC, its study day). The same line is needed again and again, and is read only once."""
    at = datetime.fromisoformat(text)
    return at, at.timestamp(), (at - timedelta(hours=4)).toordinal()


def instant(value):
    """The moment, if the text says in which time zone."""
    try:
        at = _time(value)[0]
        return at if at.tzinfo and "T" in value else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def moment(at):
    """For comparing. Two texts with different time zones can be the same moment. No time zone: the one of this computer."""
    return _time(at)[1]


def study_day(at):
    return _time(at)[2]


def in_order(history):
    return sorted(history, key=lambda e: _time(e["at"])[1])


def counts(e, void):
    """False for an answer from before the correction of its question. `void` = {question: time}"""
    return not void or e["question"] not in void or moment(e["at"]) > moment(void[e["question"]])


def independent(e, void):
    """An answer without help, that says something about one KT: only these move levels, dates and the proficiency."""
    return e["type"] == "answer" and e["place"] != "again" and not e.get("assisted") and not e.get("diagnostic") and counts(e, void)


def odds(p):
    return log(p / (1 - p))


def chance(x):
    return min(.985, max(.015, 1 / (1 + exp(-x))))


def shown(known, days, half_life, shift=0):
    """The proficiency after so many days without a question: half of what was known is left after one half-life. shift = this student."""
    return chance(odds(max(.015, known * 2 ** (-max(0, days) / half_life))) + shift)


def learned(known, points):
    """What is known after an answer, and after the explanation that follows it."""
    p = chance(odds(known) + points)
    return min(.985, p + (1 - p) * LEARNED[points < 0])


class Person:
    """What makes this student different from the average one. Every answer without help is a test of the proficiency: first the chance of a
    right answer is calculated, then it is compared with what happened. The difference moves `shift`, a little less with every answer."""

    def __init__(self):
        self.shift, self.sure = 0, 4                                        # in log-odds, and 1 / variance: +-0.5 before the first answer
        self.tests = []                                                     # [(the chance that was expected, right)]

    def compare(self, known, level, right):
        q = chance(odds(known) + self.shift)
        p = q * (1 - SLIP[level]) + (1 - q) * GUESS[level]
        slope = (1 - SLIP[level] - GUESS[level]) * q * (1 - q)
        self.sure += slope ** 2 / (p * (1 - p))
        self.shift += (right - p) * slope / (p * (1 - p)) / self.sure
        self.tests.append((p, right))


def interval(score, half_life):
    days = 0 if score <= FRESH else half_life * log2((score - .20) / (FRESH - .20))
    return timedelta(days=min(60, max(1, days)))


class KT:
    """What we know about one student and one KT."""

    def __init__(self, page_read=True, person=None):
        self.score = .30 if page_read else .20
        self.known, self.person = READ if page_read else OPENED, person
        self.half_life, self.right_days, self.wait = 3, 0, 1
        self.levels, self.today = set(), []
        self.last_day = self.since = self.mastered = self.exam = None
        self.answered = self.last_wrong = False
        self.easy_first = not page_read
        self.wrong_days, self.confused = 0, {}

        self.evidence = self.deadline = self.now = self.reason = None
        self.alone = None                                                   # the last answer without help and without an explanation before it: (moment, score)

    def schedule(self, when, right=None, latest=None):
        """The next review: the moment when recall falls to 80%, at least one day later. It never goes behind `latest`."""
        self.evidence = when
        self.reason = "reading" if right is None else "error" if not right else "curve" if self.score > FRESH else "reinforce"
        self.deadline = when.astimezone(timezone.utc) + interval(self.score, self.half_life)
        if latest:
            self.deadline = min(latest, self.deadline)

    # what it knows

    def _since(self, day):
        """The days since the last answer or page."""
        if self.last_day is None:
            return 0
        if self.evidence and self.now:
            return max(0, self.now.timestamp() - self.evidence.timestamp()) / 86400
        return day - self.last_day

    def _kept(self, day):
        """The part that is still there: half of it after one half-life."""
        return 2 ** (-self._since(day) / self.half_life)

    def recall(self, day):
        """What is probably still remembered on this day. Careful: this number decides."""
        return self.score if self.score <= .20 else .20 + (self.score - .20) * self._kept(day)

    def proficiency(self, day):
        """How probable it is that this student remembers it on this day, without help. This number is shown."""
        return shown(self.known, self._since(day), self.half_life, self.person.shift if self.person else 0)

    def hope(self, day, wait=1, level="medium"):
        """The proficiency after one right answer without help, so many days from now."""
        left = max(.015, self.known * 2 ** (-(self._since(day) + wait) / self.half_life))
        return shown(learned(left, RIGHT[level]), 0, 1, self.person.shift if self.person else 0)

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
            self.score, self.known = max(self.score, .30), max(self.known, READ)
        self.easy_first = pace != "normal"
        self.last_day = day
        self.since = day if self.since is None else self.since

    def read_again(self, pace):
        """Once more before the first answer. The day of the review stays, but a page that was only opened is read now."""
        if not self.answered and pace != "fast":
            self.score, self.known = max(self.score, .30), max(self.known, READ)
            self.easy_first = self.easy_first and pace != "normal"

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

    def touch(self, day, points, when=None, practice=False):
        """A sign from a question about another KT: moves the score and the next review, never the right days."""
        self.now, latest = when, self.deadline if practice else None
        self._move(day, points)
        if not self.today:
            self._plan(day)
            if when:
                self.schedule(when, points > 0, latest)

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
        if self.evidence:                                                   # practice after the review can bring the next one nearer, but not move it back
            self.schedule(self.evidence, not self.last_wrong, self.alone and self.alone[0].astimezone(timezone.utc) + interval(self.alone[1], self.half_life))
        if self.score >= SURE and self.right_days >= 3 and {"medium", "hard"} <= self.levels:
            if not self.mastered:
                self.wrong_days = 0
            self.mastered = self.mastered or day

    def _move(self, day, points):
        if not self.today:
            self.score, self.known = self.recall(day), max(.015, self.known * self._kept(day))
        p = 1 / (1 + exp(-(log(self.score / (1 - self.score)) + points)))
        self.score = min(.98, max(.02, p + (1 - p) * .10))                  # feedback teaches a little
        self.known = learned(self.known, points)

    def _plan(self, day):
        """The next review is on the day when recall falls to 80%."""
        self.last_day = day
        days = 0 if self.score <= FRESH else self.half_life * log2((self.score - .20) / (FRESH - .20))
        self.wait = min(60, max(1, round(days)))


class Difficulty:
    """Practice target for one concept. Independent of the spaced review calendar."""
    def __init__(self):
        self.level = "easy"
        self.medium = set()
        self.errors = 0
        self.reason = "first"
        self.doubt = False                                                  # a question with many KTs went wrong, and nobody knows which one it was

    def update(self, qid, level, right):
        self.doubt = False
        if not right:
            self.errors += 1
            self.medium.clear()
            if level == "easy" or self.errors > 1:
                self.level, self.reason = "easy", "revisit"
            else:
                self.level, self.reason = ("medium" if level == "hard" else "easy"), "down"
            return
        self.errors = 0
        if level == "hard":
            self.level, self.reason = "hard", "vary"
        elif level == "medium":
            self.medium.add(qid)
            if len(self.medium) >= 2:
                self.level, self.reason = "hard", "combine"
            else:
                self.level, self.reason = "medium", "confirm"
        elif self.level == "easy":
            self.level, self.reason = "medium", "apply"


def difficulty(history, void):
    """Rebuild targets from valid answers. Older courses encode the level in the id."""
    targets = {}
    for e in in_order(history):
        if e["type"] != "answer" or e["place"] == "again" or e.get("assisted") or not counts(e, void):
            continue
        qid = e["question"]
        main, tail = qid.rsplit("-", 1)
        if e.get("diagnostic"):
            targets.setdefault(main, Difficulty()).doubt = True             # one easy question clears it up. What is known stays
            continue
        target = main if e["right"] else blamed(e, e.get("kts", []))
        targets.setdefault(target, Difficulty()).update(qid, e.get("level", LEVEL[tail[0]]), e["right"])
    return targets


class Speed:
    """After 20 pages the expected times follow the student, not an average reader."""

    def __init__(self):
        self.pages = []

    def factor(self, least=20):
        return min(3, max(.5, median(self.pages[-60:]))) if len(self.pages) >= least else 1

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


def replay(history, void=None, until=None, now=None, each=None):
    """All KTs after all saved lines. `void` = {question: time}: answers up to then do not count. each(day, kts) is called after every study day."""
    kts, speed, person, day = {}, Speed(), Person(), None

    def close():
        for x in kts.values():
            x.end_day(day)
        if each and day is not None:
            each(day, kts)

    seen = set()
    for e in in_order(history):
        if isinstance(attempt := e.get("attemptId"), str) and attempt:
            if attempt in seen:
                continue
            seen.add(attempt)
        when = instant(e.get("recordedAt") or e["at"])
        d = max(day or 0, study_day(e["at"]))                               # a flight to the west gives no day back
        if until is not None and d > until:
            break
        if d != day:
            close()
            day = d
        if e["type"] == "page":
            pace = speed.page(e["seconds"], e["expected"])
            for k in e.get("kts") or [e["topic"]]:
                x = kts.setdefault(k, KT(pace != "fast", person))
                if x.last_day is None or not (x.evidence or when):
                    x.read(day, pace)
                    if when:
                        x.schedule(when)
                else:
                    x.read_again(pace)
        elif independent(e, void):
            _answer(kts, day, e, speed.pace(e["seconds"], e["expected"]), person)
    close()
    for x in kts.values():
        x.now = now
    return kts


def blamed(e, kts):
    """The KT that a wrong answer belongs to. In a question that mixes KTs it is the one behind the option."""
    main, picked = e["question"].rsplit("-", 1)[0], e.get("picked") or "self"
    return picked if any(k != main for k in e.get("kts", [])) and picked in kts else main


def _answer(kts, day, e, pace, person):
    main, tail = e["question"].rsplit("-", 1)
    level, place, right = LEVEL[tail[0]], e["place"], e["right"]
    others = [k for k in e.get("kts", []) if k != main]                     # a question that mixes KTs
    when, practice = instant(e.get("recordedAt") or e["at"]), place == "class"
    half = 1 / 2 / (2 if practice else 1)
    if right:
        blame = main
        for k in others:
            if k in kts:
                kts[k].touch(day, RIGHT[level] * half / (3 if pace == "fast" else 1), when, practice)
    else:
        picked = e.get("picked") or "self"
        blame = blamed(e, kts)
        if not others and picked not in ("self", main):
            x = kts.setdefault(main, KT(False, person))
            x.confused[picked] = x.confused.get(picked, 0) + 1
            if picked in kts:
                kts[picked].touch(day, WRONG[level] * half / (2 if pace == "fast" else 1), when, practice)
    x = kts.setdefault(blame, KT(False, person))
    x.now, latest = when, x.deadline if practice and x.answered else None
    if not others and not practice and pace != "fast":                      # right after the page, or in a hurry, an answer says little about the memory
        person.compare(x.known if x.today else max(.015, x.known * x._kept(day)), level, right)
    x.answer(day, level, right, pace, place)
    if when:
        x.schedule(when, right, latest)
        if not practice:
            x.alone = when, x.score
    if place == "exam":
        same = x.exam and x.exam[0] == e.get("exam")
        x.exam = (e.get("exam"), right and (x.exam[1] if same else True))


# what the pages, the reviews and Claude ask

def next_days(kts, exam_day=None):
    """The next review day of every started KT. Before an exam every mastered KT comes back once."""
    days = {k: study_day(x.deadline.astimezone(x.evidence.tzinfo).isoformat()) if x.deadline
            else x.last_day + x.wait for k, x in kts.items() if x.last_day is not None}
    if exam_day:
        first = exam_day - 14
        late = [k for k in days if kts[k].mastered and kts[k].last_day < first and days[k] >= exam_day]
        for i, k in enumerate(late):
            days[k] = first + i * 13 // len(late)
    return days


def deadlines(kts, exam_day=None):
    regular = next_days(kts)
    for k, d in next_days(kts, exam_day).items():
        x = kts[k]
        if d != regular[k] and x.deadline:
            yield k, d, datetime.fromordinal(d).replace(hour=4, tzinfo=x.evidence.tzinfo), "exam"
        else:
            yield k, d, x.deadline, x.reason


def review(kts, day, goal, exam_day=None, gentle=()):
    """The questions of today: [(kt, levels)]. First what the student is about to forget. `gentle` = the KTs that start with an easy question.

    A review is open the whole study day in which its moment falls. To wait for the minute would send home everybody who studies at the
    same hour every day: yesterday at 19:03, today at 19:00 would be too early."""
    due = [k for k, d in next_days(kts, exam_day).items() if d <= day]
    out, asked = [], 0
    for k in sorted(due, key=lambda k: kts[k].recall(day)):
        levels = kts[k].next_levels(day)
        if k in gentle and len(levels) == 1 and not kts[k].mastered:        # an easy question alone never fills the circle: a medium one follows
            levels = ["easy", "medium"]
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


def remembered(kts, day):
    """(how many of these KTs the student probably remembers, the least, the most). 8 times out of 10 the true number stands between the last two."""
    some = [x.proficiency(day) for x in kts]
    if not some:
        return 0, 0, 0
    by_luck = sum(p * (1 - p) for p in some)
    person = next((x.person for x in kts if x.person), None)
    far = 1.5 * sqrt(by_luck + (by_luck ** 2 / person.sure if person else 0))       # luck in every KT, and what is not known about this student yet
    return round(sum(some)), max(0, round(sum(some) - far)), min(len(some), round(sum(some) + far))


def check(person, last=60, least=20):
    """Does the proficiency fit this student? {"of": answers, "expected", "right", "fits"} for the last answers without help, or None: too few."""
    some = person.tests[-last:]
    if len(some) < least:
        return None
    expected, right = sum(p for p, _ in some), sum(ok for _, ok in some)
    return {"of": len(some), "expected": round(expected), "right": right, "fits": abs(expected - right) <= 1.64 * sqrt(sum(p * (1 - p) for p, _ in some))}


def curves(history, some, day, void=None, now=None, back=60, ahead=None):
    """The curve of forgetting of some KTs, from the first page to the days that come: {kt: {"past", "next", "marks"}}

    past, next   [[days from now, proficiency]]. An answer lets it jump, then it falls until the next one. `next` = if nobody asks any more
    marks        [[days from now, proficiency, right answers, wrong answers]] for every day on which it changed. Without an answer: the page was read
    back, ahead  so many days at most. ahead = {kt: days}, 7 without it"""
    parts, days, void = {k: [] for k in some}, {}, void or {}

    def look(d, kts):
        for k, mine in parts.items():
            x = kts.get(k)
            if x and x.last_day is not None:
                at = (x.evidence.timestamp() - now.timestamp()) / 86400 if x.evidence and now else x.last_day - day
                if not mine or mine[-1][1:] != (min(0, at), x.known, x.half_life):
                    mine.append((d, min(0, at), x.known, x.half_life))

    kts, last = replay(history, void, now=now, each=look), 0
    for e in in_order(history):
        last = max(last, study_day(e["at"]))
        if independent(e, void):
            k = e["question"].rsplit("-", 1)[0] if e["right"] else blamed(e, e.get("kts", []))
            if k in parts:
                days.setdefault((k, last), [0, 0])[not e["right"]] += 1
    out, tidy = {}, lambda x, p: [round(x, 2), round(p, 3)]
    for k, mine in parts.items():
        if not mine:
            continue
        shift, far = kts[k].person.shift, (ahead or {}).get(k, 7)
        mine = [x for x, after in zip(mine, [*mine[1:], (0, 0)]) if after[1] >= -back]
        step, past, marks = max(.05, (far - max(-back, mine[0][1])) / 70), [], []
        for i, (d, at, known, half) in enumerate(mine):
            start, end = max(-back, at), mine[i + 1][1] if i + 1 < len(mine) else 0
            n = max(1, ceil((end - start) / step))
            past += [tidy(x, shown(known, x - at, half, shift)) for x in (start + (end - start) * j / n for j in range(n + 1))]
            if at >= -back:
                marks.append([*tidy(at, shown(known, 0, half, shift)), *days.get((k, d), [0, 0])])
        n = max(1, ceil(far / step))
        out[k] = {"past": past, "next": [tidy(x, shown(known, x - at, half, shift)) for x in (far * j / n for j in range(n + 1))], "marks": marks}
    return out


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
        out[k] = {"status": x.status(day), "score": round(x.score, 2), "recall": round(x.proficiency(day), 2),
                  "right_days": min(3, x.right_days), "next": iso(max(day, days[k])),
                  "exam": None if x.exam is None else "right" if x.exam[1] else "wrong", "confused_with": x.confused}
    for k, d, at, reason in deadlines(kts, exam_day):
        if at and k in out:
            x = kts[k]
            out[k].update(next_at=at.isoformat(), evidence_at=x.evidence.isoformat(), reason=reason, rule="spacing-1")
    done = sum(v["status"] in ("mastered", "refresh") for v in out.values())
    return {"day": iso(day), "mastered": done, "of": len(out),
            "average": round(sum(v["recall"] for v in out.values()) / max(1, len(out)), 2), "kts": out}
