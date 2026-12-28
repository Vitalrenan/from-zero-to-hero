"""How long a course takes: simulated students study it with the real engine, so the reviews count, too.

They study 6 days a week. The reviews of the day come first, the rest of the time goes into the next class, and at most one
class ends on one day. Two students: `quick` rarely makes a mistake, `typical` has to learn many things twice.
The result is an estimate, not a promise.
"""
import random
from functools import lru_cache
from statistics import mean, median

from .engine import KT, review, room_for_a_class
from .graph import A_KT
from .limits import CLASSES

A_QUESTION = 40 / 60                                                        # minutes
FREE = 7                                                                    # every 7th day is free
LAST = 1000                                                                 # days. A course of 60 classes with 10 minutes a day needs about 600
ENOUGH = .75                                                                # share of the KTs that must be mastered on the day of the exam
RUNS = 7, 31                                                                # luck counts, so every student studies the course several times
RIGHT = {"quick": {"easy": .97, "medium": .92, "hard": .85}, "typical": {"easy": .95, "medium": .88, "hard": .78}}


class Student:
    """One student and one KT, from the class on."""

    def __init__(self, kind, day, rnd):
        self.kind, self.rnd, self.kt = kind, rnd, KT()
        self.knows = kind == "quick" or rnd.random() < .6
        self.memory, self.last = 4, day
        self.kt.answer(day, "easy", self.right("easy"), place="class")

    def right(self, level):
        ok = self.rnd.random() < (RIGHT[self.kind][level] if self.knows else .25)
        if not ok and self.rnd.random() < .5:
            self.knows = True                                               # the feedback helped
        return ok

    def review(self, day):
        if self.kind == "typical" and self.rnd.random() > 2 ** (-(day - self.last) / self.memory):
            self.knows = False
        got = []
        for level in self.kt.next_levels(day):
            got.append(self.right(level))
            self.kt.answer(day, level, got[-1])
        self.kt.end_day(day)
        self.memory, self.last = self.memory * 1.8 if all(got) else max(3, self.memory * .7), day
        return len(got)


def study(stops, minutes, goal, kind, seed=0, exam=None):
    """`stops` = [(minutes, how many new KTs)] of all classes and exams, `goal` = questions a day, `exam` = days until the exam.
    Returns ([the day of every stop], day when 90% of the KTs are mastered, share of the KTs that is mastered at the end)."""
    rnd, people, todo = random.Random(f"{seed} {kind}"), {}, list(stops)[::-1]
    size, time, read, done = sum(n for _, n in stops), 0, [], 0
    for day in range(1, exam or LAST):
        if day % FREE == 0:
            continue
        asked = sum(people[k].review(day) for k, _ in review({k: s.kt for k, s in people.items()}, day, goal, exam))
        if todo and room_for_a_class(asked, goal):
            time += max(0, minutes - asked * A_QUESTION)
            if time >= todo[-1][0]:
                time = 0
                read.append(day)
                for _ in range(todo.pop()[1]):
                    people[len(people)] = Student(kind, day, rnd)
        done = sum(1 for s in people.values() if s.kt.mastered)
        if not todo and done >= (size if exam else .9 * size):              # an exam next year: nothing new happens until then
            return read, day, done / size
    return read, exam or LAST, done / max(1, size)


@lru_cache(None)
def look(stops, minutes, goal, exam=None):
    """{"read", "mastered", "share"}: (quick, typical). Days from today. `read` is LAST when there is not enough time before the exam."""
    out = {"read": (), "mastered": (), "share": ()}
    runs = min(RUNS[1], max(RUNS[0], 700 // max(1, sum(n for _, n in stops)))) | 1     # one wrong answer moves a small course more: more runs
    for kind in RIGHT:
        got = [study(stops, minutes, goal, kind, seed, exam) for seed in range(runs)]
        out["read"] += (median(read[-1] if len(read) == len(stops) else LAST for read, _, _ in got),)
        out["mastered"] += (median(day for _, day, _ in got),)
        out["share"] += (mean(share for *_, share in got),)
    return out


def stops(modules, kts=None):
    """The classes and module exams of a syllabus. `kts` = {class id: number of KTs}, when they are known."""
    out = []
    for i, m in enumerate(modules):
        new = [(kts or {}).get(c["id"]) or max(1, round((c["minutes"] or 12) / A_KT)) for c in m["classes"]]
        out += [(c["minutes"] or 12, n) for c, n in zip(m["classes"], new)]
        out.append((round(exam_questions(sum(new), i == 0) * A_QUESTION), 0))
    return tuple(out)


def exam_questions(kts, first_module):
    """1 question for every KT, 1 mixed question for 4 KTs, and 2 old ones."""
    return kts + kts // 4 + (0 if first_module else 2)


def spare(exam):
    """The last days before the exam are only for reviews."""
    return min(7, exam // 3)


def fits(stops, minutes, goal, exam):
    """yes: a typical student has read everything some days before the exam, and has mastered most of it on that day.
    tight: everything is read, but there is little time for reviews. no: some classes are not read."""
    got = look(stops, minutes, goal, exam)
    read, share = got["read"][1], got["share"][1]
    return "yes" if read <= exam - spare(exam) and share >= ENOUGH else "tight" if read < exam else "no"


@lru_cache(None)
def room(exam, minutes, goal):
    """How many classes of 12 minutes a typical student can read before the exam, with some days left for reviews."""
    course = lambda n: stops([{"classes": [{"id": "", "minutes": 12}] * min(5, n - i)} for i in range(0, n, 5)])
    last, largest, read = exam - spare(exam), course(CLASSES), []
    for seed in range(RUNS[0]):                                             # a quick guess with the largest course
        days = study(largest, minutes, goal, "typical", seed, exam)[0]
        read.append(sum(day <= last and new > 0 for day, (_, new) in zip(days, largest)))
    n = max(1, round(median(read)))
    while n > 1 and look(course(n), minutes, goal, exam)["read"][1] > last:     # the last module exam needs its time, too
        n -= 1
    return n
