"""Simulated students. They answer through the real engine, so a change of the formula shows here first.

python tests/students.py          -> the tables of the plan (Module 6)
"""
import os
import random
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin", "skills", "from-zero-to-hero", "scripts"))
from parts.engine import KT, review as today                                # noqa: E402

LEVELS = ("easy", "medium", "hard")
RIGHT = {  # chance of a right answer: easy, medium, hard
    "knows it well": (.97, .92, .85), "right, but slow": (.95, .90, .80), "only memorizes": (.95, .40, .25),
    "guesses": (.25, .25, .25), "clicks": (.25, .25, .25)}
LEARN = {"normal": (.60, .50), "weak start": (.40, .35)}                    # knows it after the class, learns from an error
REMEMBERS = "remembers answers"

# what the plan says: mastered on day 14, 30, 60 in %
PLAN = {"knows it well": (88, 99, 100), "right, but slow": (97, 100, 100), "normal": (64, 94, 100),
        "weak start": (61, 93, 100), "only memorizes": (2, 5, 10), "guesses": (0, 1, 2), "clicks": (0, 0, 0),
        REMEMBERS: (98, 100, 100)}
PROTECT = {"final rule": 10, "easy third question": 32, "errors cost nothing": 74}    # only memorizes, day 60
DAYS = {(20, 15): (18, 30), (60, 30): (26, 44), (125, 30): (52, 97), (125, 45): (40, 68)}    # 90% mastered: good, normal


class Easy3(KT):
    """Only 3 questions per KT: the final check has to use the easy one."""
    def next_levels(self, day):
        return ["medium", "hard", "easy"] if self.right_days >= 2 and not self.mastered else super().next_levels(day)


class Free(KT):
    """Wrong answers cost no right day."""
    def end_day(self, day):
        before = self.right_days
        super().end_day(day)
        self.right_days = max(before, self.right_days)


RULES = {"final rule": KT, "easy third question": Easy3, "errors cost nothing": Free}


class Student:
    """One student on one KT."""
    def __init__(self, kind):
        self.kind, self.knows = kind, random.random() < LEARN.get(kind, (1, 0))[0]
        self.memory, self.last, self.seen = 4, 0, set()

    def forget(self, day):
        if self.kind in LEARN and self.knows and random.random() > 2 ** (-(day - self.last) / self.memory):
            self.knows = False
        self.last = day

    def answer(self, level):
        i, time = LEVELS.index(level), random.lognormvariate(0, .45)
        if self.kind in LEARN:
            ok = random.random() < ((.95, .88, .78)[i] if self.knows else .25)
            if not ok and random.random() < LEARN[self.kind][1]:
                self.knows = True
        elif self.kind == REMEMBERS:
            ok = random.random() < (.95 if level in self.seen else .35)
            self.seen.add(level)
        else:
            ok = random.random() < RIGHT[self.kind][i]
        if self.kind == "clicks":
            time = random.uniform(.08, .28)
        if self.kind == "right, but slow":
            time = random.uniform(2.6, 4)
        return ok, "fast" if time < .3 else "slow" if time > 2.5 else "normal"

    def review(self, k, day):
        self.forget(day)
        levels, all_ok = k.next_levels(day), True
        for level in levels:
            ok, pace = self.answer(level)
            k.answer(day, level, ok, pace)
            all_ok &= ok
        k.end_day(day)
        self.memory = self.memory * 1.8 if all_ok else max(3, self.memory * .7)
        return len(levels)


def types(kind, rule="final rule", n=4000, last=60, seed=21):
    """% mastered on day 14, 30, 60; typical day and questions; how many of them really know it."""
    random.seed(f"{seed} {kind} {rule}")
    done = []
    for _ in range(n):
        k, s = RULES[rule](), Student(kind)
        k.answer(0, "easy", s.answer("easy")[0], place="class")
        questions, due = 1, 1
        for day in range(1, last + 1):
            if day < due:
                continue
            questions += s.review(k, day)
            due = day + k.wait
            if k.mastered:
                done.append((day, questions, s.knows))
                break
    share = [100 * sum(d[0] <= x for d in done) / n for x in (14, 30, 60)]
    typical = (st.median(d[0] for d in done), st.median(d[1] for d in done)) if done else (None, None)
    return share, typical, 100 * sum(d[2] for d in done) / len(done) if done else None


def course(kind, size, goal, seed=0, per_day=6, last=400):
    """The day when 90% of the KTs of a course are mastered."""
    random.seed(f"{seed} {kind} {size} {goal}")
    kts, students = {}, {}
    for day in range(1, last + 1):
        asked = 0
        for k, levels in today(kts, day, goal):
            asked += students[k].review(kts[k], day)
        if len(kts) < size and asked <= goal * .7:
            for _ in range(min(per_day, size - len(kts))):
                k, s = KT(), Student(kind)
                s.last = day
                k.answer(day, "easy", s.answer("easy")[0], place="class")
                kts[len(kts)] = k
                students[len(students)] = s
        if sum(1 for x in kts.values() if x.mastered) >= .9 * size:
            return day
    return last


def _job(job):
    what, args = job
    return globals()[what](*args)


def tables(workers=None):
    """All tables, on half of the processors."""
    jobs = [("types", (kind,)) for kind in PLAN] + [("types", ("only memorizes", r)) for r in PROTECT]
    runs = [(kind, size, goal, seed) for size, goal in DAYS for kind in ("knows it well", "normal")
            for seed in range(8 if size < 100 else 4)]
    jobs += [("course", r) for r in runs]
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) // 2)) as pool:
        got = list(pool.map(_job, jobs))
    n = len(PLAN)
    days = {}
    for r, d in zip(runs, got[n + len(PROTECT):]):
        days.setdefault((r[1], r[2]), {}).setdefault(r[0], []).append(d)
    return (dict(zip(PLAN, got[:n])), dict(zip(PROTECT, (g[0][2] for g in got[n:]))),
            {k: tuple(st.median(v[s]) for s in ("knows it well", "normal")) for k, v in days.items()})


if __name__ == "__main__":
    import time
    start = time.time()
    kinds, protect, days = tables()
    for kind, (share, typical, real) in kinds.items():
        print(f"{kind:18} day 14/30/60: {share[0]:5.1f} {share[1]:5.1f} {share[2]:5.1f}   plan {PLAN[kind]}   typical day {typical[0]}, "
              f"{typical[1]} questions" + (f", really knows it {real:.0f}%" if kind in LEARN else ""))
    print("only memorizes, day 60:", {k: round(v) for k, v in protect.items()}, "plan", PROTECT)
    print("days until 90% mastered (good, normal):", days, "plan", DAYS)
    print("seconds", round(time.time() - start, 1), "processors", os.cpu_count())
