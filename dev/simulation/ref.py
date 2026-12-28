from math import log, exp, log2

RIGHT = {"easy": 1.34, "medium": 1.50, "hard": 1.67}      # ln((1 - slip) / guess)
WRONG = {"easy": -2.71, "medium": -2.08, "hard": -1.45}   # ln(slip / (1 - guess))

class KT:
    def __init__(self, page_read=True):
        self.score = .30 if page_read else .20
        self.half_life, self.right_days, self.wait = 3, 0, 1
        self.levels, self.today = set(), []
        self.last_day = self.mastered = None

    def recall(self, day):                      # what is probably still remembered on this day
        if self.last_day is None or self.score <= .20: return self.score
        return .20 + (self.score - .20) * 2 ** (-(day - self.last_day) / self.half_life)

    def next_levels(self, day):                 # which questions to ask in the daily review
        new = [x for x in ("medium", "hard") if x not in self.levels] or ["hard", "medium"]
        both = new + [x for x in ("medium", "hard") if x not in new]
        if self.mastered: return [both[day % 2]]
        if self.right_days >= 2: return ["medium", "hard", both[0]]        # final check
        if self.recall(day) < .35: return ["easy", "medium"]               # weak: restart gently
        return ["medium"] if self.recall(day) < .50 else [both[0]]

    def answer(self, day, level, right, pace="normal", place="review"):
        if not self.today: self.score = self.recall(day)
        points = (RIGHT if right else WRONG)[level]
        if pace == "fast": points /= 3 if right else 2
        if place == "class": points /= 2
        p = 1 / (1 + exp(-(log(self.score / (1 - self.score)) + points)))
        self.score = min(.98, max(.02, p + (1 - p) * .10))                 # feedback teaches a little
        if place == "class": self.last_day = day; return                   # never changes right days
        if right and pace != "fast": self.levels.add(level)
        self.today.append((level, right, pace))

    def end_day(self, day):
        t = self.today
        if not t: return
        gap = 0 if self.last_day is None else day - self.last_day
        need = 3 if self.right_days == 2 and not self.mastered else 1
        if not all(x[1] for x in t):                                       # wrong day
            self.right_days = max(0, self.right_days - 1)
            self.half_life = max(2, self.half_life / 2)
        elif len(t) >= need and any(x[0] != "easy" for x in t) and all(x[2] != "fast" for x in t):
            self.right_days += 1                                           # right day
            slow = any(x[2] == "slow" for x in t)
            self.half_life *= 1 + (.5 if slow else 1) * min(1, gap / self.wait)
        self.last_day, self.today = day, []
        self.wait = 1 if self.score <= .80 else min(60, max(1, round(self.half_life * log2((self.score - .20) / .60))))
        if self.score >= .95 and self.right_days >= 3 and {"medium", "hard"} <= self.levels:
            self.mastered = self.mastered or day
