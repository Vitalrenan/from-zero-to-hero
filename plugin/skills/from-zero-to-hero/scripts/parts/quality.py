"""The checks of the questions: how many, which levels, fair options, and nothing that is not in the files of the student.

files.py checks the form of every single question. Here is what only shows when you see the questions together and next to
their pages. A script cannot say if a question is good. It finds what is certainly wrong, and lists what Claude must look at.
"""
import difflib
import json
import re
from collections import Counter
from functools import lru_cache

from . import graph
from .files import ASSETS, Problem, answers, calculate, near, plain

# KTs in the course: easy, medium, hard questions for every KT, and how many medium and hard ones of them are only for exams
AMOUNT = ((40, (2, 4, 3), (1, 1)), (70, (2, 3, 2), (1, 0)), (130, (1, 3, 1), (1, 0)), (250, (1, 2, 1), (0, 0)), (10 ** 6, (1, 1, 1), (0, 0)))
LEVELS = ("easy", "medium", "hard")
WORDS = {"easy": 25, "medium": 50, "hard": 80}                              # in the question. An option and the feedback:
OPTION, WHY = 16, 40
LONGEST = .45                                                               # share of the questions where the right option is the longest. By luck: .25
ALL = r"\b(all|none) of (the above|these)\b|\b(todas|ninguna) (las|de las) anteriores\b|\b(todas|nenhuma) (as|das) (anteriores|alternativas)\b"


def amount(n):
    """({"easy": 2, …}, {"medium": 1, "hard": 1}) for a course with n KTs. The second part is for exams only."""
    _, all_, exam = next(row for row in AMOUNT if n <= row[0])
    return dict(zip(LEVELS, all_)), dict(zip(LEVELS[1:], exam))


def told(some):
    return ", ".join(f"{n} {level}" for level, n in some.items() if n)


# words and numbers

@lru_cache(50_000)
def stem(word):
    """'proibições', 'proibição' -> 'proibi': the same word in other forms."""
    w = plain(word)
    if len(w) > 4:
        w = re.sub(r"(es|s)$", "", w)
    if len(w) > 4:
        w = re.sub(r"[aeo]$", "", w)
    return w[:6]


def stems(text):
    return {stem(w) for w in re.findall(r"[^\W\d_]{3,}", text)}


NUMBER = r"\d+(?:[.,]\d+)*"


@lru_cache(20_000)
def values(text):
    """'1.331' -> {1331.0, 1.331}: a number in English and in Portuguese. The language does not matter here."""
    out = set()
    for big, small in ((",", "."), (".", ",")):
        if re.fullmatch(rf"(\d{{1,3}}(\{big}\d{{3}})+|\d+)(\{small}\d+)?", text):
            out.add(float(text.replace(big, "").replace(small, ".")))
    return frozenset(out or {float(x) for x in re.findall(r"\d+", text)})   # 2.10.5, or a date like 7,9,1822


def numbers(text):
    return {v for x in re.findall(NUMBER, text) for v in values(x)}


def common(lang):
    """Everyday words. They can stand in every question."""
    if not common.known:
        common.known = {k: {stem(w) for w in v.split()} for k, v in json.loads((ASSETS / "words.json").read_text("utf-8")).items()}
    return common.known.get(lang, set())


common.known = {}


def answer(q):
    """What is right, as one text."""
    return " . ".join([*q["right"], *q["answers"], *(x for p in q["pairs"] for x in p), *q["order"]])


def diagram_text(d):
    """Only count words the student sees, not the names of the drawing symbols."""
    parts = d.get("parts", [])
    if d.get("kind") == "illustration":
        return " ".join(re.sub(r"(::|[+])\s*\S+", " ", part) for part in parts)
    return " ".join(parts)


def said(q):
    """The question with its answer and feedback. The wrong options are not here: they are wrong on purpose."""
    return " . ".join([q["q"], answer(q), q["why"], *(diagram_text(x["visual"]) for x in (q, *q["wrong"]) if "visual" in x)])


def wrong(q):
    return " . ".join(x["text"] for x in q["wrong"])


def names(text):
    """Words with a capital letter that are not the first word of a sentence: people, places, products."""
    out = []
    for m in re.finditer(r"(?<![^\W_])[^\W\d_a-zà-öø-ÿ][\w'’-]+", text):
        before = text[:m.start()].rstrip(" \"'“”«»‘’(*")
        if before and before[-1] not in ".?!:;…¿¡–-→=/|":
            out.append(m[0])
    return out


class Files:
    """What the files of the student and the pages of the course say. Every page of them is read once."""

    def __init__(self, c):
        self.c, self.lang = c, c.course.get("language")
        p = c.profile
        world = " ".join([*answers(p), *(x.get("detail", "") for k in ("hobbies", "interests") for x in p.get(k, [])), *p.get("before", [])])
        course = [t for x in c.classes.values() for ch in x["chapters"] for t in ch["topics"]]
        pages = " ".join(" ".join([t["title"], t.get("idea", ""), *t["bullets"], t.get("more", ""), t.get("formula", ""), t.get("code", "") or "",
                                   diagram_text(t.get("diagram", {}))]) for t in course)
        everything = " ".join([" ".join(x["title"] + " " + x["text"] for x in c.raw.values()), pages, *(x["name"] for x in c.kts.values())])
        self.stems, self.numbers = stems(everything), numbers(everything)
        self.world = stems(world)
        self.page = lru_cache(None)(self._page)

    def _page(self, where):
        """(stems, numbers) of the source pages."""
        text = " ".join(self.c.raw[w]["title"] + " " + self.c.raw[w]["text"] for w in where if w in self.c.raw)
        return stems(text), numbers(text)

    def strange(self, q):
        """Words of a question that nobody knows: not in the files, not an everyday word, not from the scene."""
        known = self.stems | self.world | common(self.lang) | stems(" ".join(q["words"]))
        text = said(q) + " . " + wrong(q)
        return list(dict.fromkeys(w for w in re.findall(r"[^\W\d_]{4,}", text) if stem(w) not in known))

    def invented(self, q):
        """Names and numbers that are not in the files. They sound like facts."""
        extra = " ".join(q["words"])
        known = self.stems | self.world | stems(extra) | common(self.lang)
        out = [w for w in names(said(q)) + names(wrong(q)) if len(w) > 2 and any(stem(x) not in known for x in re.findall(r"[^\W\d_]{3,}", w))]
        have = self.numbers | numbers(extra)
        new = [x for x in re.findall(NUMBER, said(q)) if not any(v in have or v <= 12 for v in values(x))]
        if new and q["calc"]:                                               # the numbers of a case, and what comes out of them
            have = calculated(q["q"], q["calc"])
            new = [x for x in new if not any(round(v, 2) in have for v in values(x))]
        return list(dict.fromkeys(out + new))


@lru_cache(2000)
def calculated(text, calc):
    """All numbers of a calculation, also the steps on the way: 800 and 5% -> 40, 840."""
    first = numbers(text) | {float(x) for x in re.findall(r"\d+(?:\.\d+)?", calc)} | {100.0}
    step = lambda some: {round(x, 2) for a in some for b in first for x in (a + b, a - b, b - a, a * b, a * b / 100, *((a / b,) if b else ()), *((b / a,) if a else ()))}
    one = step(first)
    return {round(x, 2) for x in first} | one | step(one)


# all checks

def size(c):
    """How many KTs the course will have. Classes without KTs yet: a guess from their minutes."""
    homes = {x["home"] for x in c.kts.values()}
    return len(graph.active(c)) + sum(max(1, round((x["minutes"] or 12) / graph.A_KT)) for x in c.classes_in_order() if x["id"] not in homes)


def written(c):
    """{module: path} of all modules that have a file with questions."""
    return {path.stem: path.relative_to(c.folder).as_posix() for path in sorted((c.folder / "5-questions").glob("M*.txt"))}


def problems(c):
    found = []
    bad = lambda path, line, text: found.append(Problem(path, line, text))
    if not c.questions or not c.kts:
        return found
    files, order = Files(c), list(graph.active(c))
    for q in c.questions.values():
        _one(q, files, lambda text: bad(q["path"], q["line"], text))
    if c.index:
        _twice(c, bad)
        for module, path in written(c).items():
            mine = [q for q in c.questions.values() if q["path"] == path]
            _amount(c, module, path, mine, order, bad)
            _file(c, path, mine, bad)
        _scenes(c, bad)
        _pages(c, bad)
        _compare(c, bad)
    return found


def _one(q, files, bad):
    name, level = f"`{q['id']}`", q["level"]
    words = lambda text: len(re.findall(r"\S*\w\S*", text))
    if (n := words(q["q"])) > WORDS.get(level, 99):
        bad(f"{name} has {n} words. {WORDS[level]} is the limit for {level}.")
    options = q["right"] + [w["text"] for w in q["wrong"]]
    if long := [x for x in options if words(x) > OPTION]:
        bad(f"{name}: the option `{long[0][:40]}…` has {words(long[0])} words. {OPTION} is the limit.")
    if (n := words(q["why"])) > WHY:
        bad(f"{name}: the feedback has {n} words. {WHY} is the limit: 1 or 2 short sentences.")
    if any(re.search(ALL, x, re.I) for x in options):
        bad(f"{name}: no option like `all of the above`. Write a real confusion.")
    if q["wrong"] and q["right"]:
        a, b = min(map(len, q["right"])), max(len(w["text"]) for w in q["wrong"])
        if a > 2 * b and a > 40:
            bad(f"{name}: the right option is much longer than the others. Everybody sees that. Shorten it.")
    if level == "hard":
        kts = [k for k in q["kts"] if k]
        if not 2 <= len(kts) <= 4:
            bad(f"{name} is hard, so it mixes 2 to 4 KTs: `kts: {q['kts'][0]}, …`. It has {len(kts)}.")
        elif other := [w["kt"] for w in q["wrong"] if w["kt"] not in (*kts, "self")]:
            bad(f"{name}: a wrong option names `{other[0]}`, and this KT is not in `kts:`. In a hard question every wrong option fails in one of its KTs.")
    if q["from"] and all(w in files.c.raw for w in q["from"]):
        there, count = files.page(tuple(q["from"]))
        own = " ".join(files.c.kts[k]["name"] for k in q["kts"] if k in files.c.kts)
        mine = stems(said(q)) & there & (stems(own) | stems(said(q)) - common(files.lang))
        if not mine and not numbers(said(q)) & count:
            bad(f"{name}: no word of it is on {', '.join(q['from'])}. Is this the right source page?")
        if q["type"] != "order" and not q["calc"]:
            result = numbers(" ".join(q["right"] + q["answers"]))
            if new := sorted(v for v in result if v > 12 and v not in count and v not in files.numbers):
                bad(f"{name}: {new[0]:g} is not in the files. Show how you got it: `calc: 1000 * 1.10 ** 3 = 1331`.")
    if q["calc"]:
        try:
            got = calculate(q["calc"].rpartition("=")[2])
            if not any(abs(got - v) <= max(.006, abs(got) * 6e-4) or abs(got - v / 100) < 1e-6 for v in numbers(said(q))):
                bad(f"{name}: the result of `calc:` is {got:g}, but neither the answer nor the feedback says it.")
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
            pass                                                            # files.py has said it already
    if strange := files.invented(q):
        bad(f"{name}: {', '.join(f'`{x}`' for x in strange[:4])} is not in the files. Invented? Then change it. Only a word of the scene? `scene: {q['scene']} | {strange[0]}`.")


def _amount(c, module, path, mine, order, bad):
    """Every KT of this module has its questions, and the daily review can always ask one."""
    want, exam = amount(size(c))
    last = {}                                                               # {class: place of its last KT}
    for i, k in enumerate(order):
        last[c.kts[k]["home"]] = i
    here = [k for k in order if (c.kts[k]["home"] or "").startswith(module)]
    for q in mine:
        k = q["kts"][0]
        if k in order and k not in here:
            bad(path, q["line"], f"`{q['id']}`: this KT belongs to {(c.kts[k]['home'] or '?')[:3]}.txt.")
        later = [x for x in q["kts"] if x in order and order.index(x) > (order.index(here[-1]) if here else -1)]
        if later:
            bad(path, q["line"], f"`{q['id']}` mixes `{later[0]}`, and that comes in a later module. Use KTs of this module or earlier ones.")
    for k in here:
        some = [q for q in mine if q["kts"][0] == k]
        line = min((q["line"] for q in some), default=1)
        have = {level: sum(q["level"] == level for q in some) for level in LEVELS}
        if not some:
            bad(path, 1, f"`{k}` has no question. It needs {told(want)}.")
            continue
        least, sure = dict(want), dict(exam)
        if any(q["few"] for q in some) and want["hard"] > 1:                # the files connect this idea with too little: better fewer than invented
            least["hard"], sure["hard"] = 1, 0
        if any(have[x] < least[x] for x in LEVELS):
            bad(path, line, f"`{k}` has {told(have)}. It needs {told(least)}.")
        if sum(have.values()) > 9:
            bad(path, line, f"`{k}` has {sum(have.values())} questions. 9 is the limit.")
        kept = {level: sum(q["level"] == level and q["exam"] for q in some) for level in exam}
        if any(kept[x] < n for x, n in sure.items()):
            bad(path, line, f"`{k}` has {told(kept) or 'no questions'} with `exam: yes`. It needs {told(sure)}: the student sees them for the first time in the exam.")
        elif any(have[x] - kept[x] < min(want[x] - exam[x], least[x] - sure[x]) for x in exam):
            bad(path, line, f"`{k}` keeps too many questions for exams. The daily review needs {told({x: min(want[x] - exam[x], least[x] - sure[x]) for x in exam})}.")
        review = [q for q in some if not q["exam"] and q["level"] != "easy"]
        if review and all(q["scene"] != "neutral" for q in review):
            bad(path, line, f"`{k}` has no medium or hard question with `scene: neutral` outside the exams. The student must know the idea, not only the scene.")
        hard = [q for q in review if q["level"] == "hard"]
        if hard and all(any(x in order and order.index(x) > last[c.kts[k]["home"]] for x in q["kts"]) for q in hard):
            bad(path, hard[0]["line"], f"every hard question of `{k}` needs a later class. The review after this class has none to ask: one must use only KTs up to {c.kts[k]['home']}.")
        right = [plain(answer(q)) for q in some if q["type"] in ("one", "word", "number", "picture")]
        if same := next((x for x in right if len(some) > 4 and right.count(x) > len(some) / 2), None):
            bad(path, line, f"{right.count(same)} of {len(some)} questions of `{k}` have the same right answer: `{same[:50]}`. Ask also from the other side.")


def _file(c, path, mine, bad):
    """What only shows in many questions: a habit of the writer."""
    longest = []
    some = [q for q in mine if q["type"] in ("one", "picture") and q["right"] and q["wrong"]]
    for q in some:
        if len(q["right"][0]) > 1.1 * max(len(w["text"]) for w in q["wrong"]) and len(q["right"][0]) > 8:
            longest.append(q)
    if len(some) >= 12 and len(longest) > LONGEST * len(some):
        bad(path, 1, f"in {len(longest)} of {len(some)} questions the right option is the longest. Students learn that fast. Shorten some, or make a wrong one longer: "
                     f"{', '.join(q['id'] for q in longest[:6])}{' …' if len(longest) > 6 else ''}.")
    kinds = {q["type"] for q in mine}
    if len(mine) >= 20 and len(kinds) < 4:
        bad(path, 1, f"only the types {', '.join(sorted(kinds))}. Use also pairs, order, number, word, two or picture where they fit: at least 4 types in a module.")


def _twice(c, bad):
    seen, by = {}, {}
    for q in c.questions.values():
        text = plain(re.sub(r"\W+", " ", q["q"])).strip()
        first = seen.setdefault(text, q)
        if first is not q:
            bad(q["path"], q["line"], f"`{q['id']}` asks the same as `{first['id']}`.")
            continue
        for other, before in by.setdefault(q["kts"][0], []):
            if difflib.SequenceMatcher(None, text, before, False).quick_ratio() > .9 and difflib.SequenceMatcher(None, text, before, False).ratio() > .9:
                bad(q["path"], q["line"], f"`{q['id']}` is almost the same as `{other['id']}`. Ask about another case.")
                break
        by[q["kts"][0]].append((q, text))


SHARE = {"career": .5, "hobbies": .3, "places": .2}                         # of the questions with a scene: 5, 3 and 2 of 10


def shares(profile):
    """The same shares when an answer is missing: {"career": .625, "hobbies": .375} without places"""
    there = set(answers(profile).values())
    return {k: v / sum(SHARE[x] for x in SHARE if x in there) for k, v in SHARE.items() if k in there}


def _slug(x):
    return re.sub(r"\W+", "-", plain(x)).strip("-")


def _groups(c, questions):
    """How many of the questions with a scene belong to career, hobbies and places."""
    known = {_slug(k): v for k, v in answers(c.profile).items()}
    return Counter(known[s] for q in questions if (s := _slug(q["scene"] or "")) in known)


def _scenes(c, bad):
    p = c.profile
    mine = list(answers(p))
    known, seen = {_slug(x): x for x in [*p.get("before", []), *mine]}, {}
    for q in c.questions.values():
        if q["scene"] in (None, "neutral"):
            continue
        name = known.get(_slug(q["scene"]))
        if not name:
            bad(q["path"], q["line"], f"`{q['id']}`: `{q['scene']}` is no answer in profile.json.{near(q['scene'], mine)} Without a scene: `neutral`.")
        seen.setdefault(name, []).append(q)
    exam = [q for q in c.questions.values() if q["exam"]]
    if len(exam) >= 12 and sum(q["scene"] != "neutral" for q in exam) > .45 * len(exam):
        bad(exam[0]["path"], 1, f"{sum(q['scene'] != 'neutral' for q in exam)} of {len(exam)} exam questions have a scene. A third at most: a real exam is neutral.")
    if "interests" in p:
        return _old_scenes(c, bad, mine, seen)
    for path in written(c).values():
        some = [q for q in c.questions.values() if q["path"] == path]
        with_one = sum(q["scene"] not in (None, "neutral") for q in some)
        if len(some) >= 12 and with_one > .4 * len(some):
            bad(path, 1, f"{with_one} of {len(some)} questions have a scene. One in 3 is right: make the ones neutral where nobody in this scene really needs the idea.")
    have, want = _groups(c, c.questions.values()), shares(p)
    if (n := sum(have.values())) >= 10 and any(abs(have[k] / n - x) > .15 for k, x in want.items()):
        bad(next(q["path"] for q in c.questions.values() if q["scene"] != "neutral"), 1,
            "of the questions with a scene, " + ", ".join(f"{have[k] / n:.0%} use {k} (about {x:.0%} is right)" for k, x in want.items()) + ".")


def _old_scenes(c, bad, answers, seen):
    """Courses from before 1.1 have interests, and more scenes."""
    n = sum(map(len, seen.values()))
    if n >= 24 and len(answers) >= 4:
        for name, some in seen.items():
            if name in answers and len(some) > .4 * n:
                bad(some[-1]["path"], 1, f"`{name}` has {len(some)} of {n} scenes. A third is enough: use the other answers, too: {', '.join(x for x in answers if x != name)}.")
    medium = [q for q in c.questions.values() if q["level"] == "medium" and not q["exam"]]
    if len(medium) >= 12 and answers and not .3 <= (share := sum(q["scene"] == "neutral" for q in medium) / len(medium)) <= .75:
        bad(medium[0]["path"], 1, f"{share:.0%} of the medium questions are neutral. About half is right.")


def _pages(c, bad):
    """The exercises between the pages."""
    for x in c.classes.values():
        for t in (t for ch in x["chapters"] for t in ch["topics"]):
            for q in (c.questions[q] for q in t.get("exercise", ()) if q in c.questions):
                if q["exam"] or q["level"] != "easy":
                    bad(x["path"], t["at"]["exercise"], f"`{q['id']}` is {'only for exams' if q['exam'] else q['level']}. Between the pages stand easy questions.")


def _compare(c, bad):
    """Two KTs that people confuse need a page that compares both."""
    kts, there = graph.active(c), written(c)
    have = {frozenset(x["kts"]) for x in c.compare}
    lines = {tuple(sorted(x["kts"])): x["line"] for x in c.compare}
    for a, b in graph.pairs(kts, "vs"):
        if frozenset((a, b)) not in have and all((kts[k]["home"] or "")[:3] in there for k in (a, b)):
            bad("4-knowledge/compare.txt", max(lines.values(), default=1), f"`{a} vs {b}` is missing. After 2 wrong answers the student gets this page: `{a} vs {b} | S01-p1`, then same, differs, remember.")
    for x in c.compare:
        if not 1 <= len(x["differs"]) <= 4:
            bad("4-knowledge/compare.txt", x["line"], f"`{' vs '.join(x['kts'])}` has {len(x['differs'])} lines `differs:`. It needs 1 to 4.")
        for text in [x["same"] or "", x["remember"] or "", *(cell for row in x["differs"] for cell in row)]:
            if len(text) > 90:
                bad("4-knowledge/compare.txt", x["line"], f"`{text[:40]}…` has {len(text)} letters. 90 is the limit.")


def look_pages(c, most=25):
    """For Claude: words of the pages that are in no file of the student. A page shows facts, so nothing comes from the head of the writer."""
    known, out = stems(" ".join(x["title"] + " " + x["text"] for x in c.raw.values())) | common(c.course.get("language")), []
    for cid, x in c.classes.items():
        words = {}
        for t in (t for ch in x["chapters"] for t in ch["topics"]):
            for w in re.findall(r"[^\W\d_]{4,}", " ".join([t.get("idea", ""), *t["bullets"], t.get("more", ""), diagram_text(t.get("diagram", {}))])):
                if stem(w) not in known:
                    words.setdefault(stem(w), f"{w} (line {t['line']})")
        if words:
            some = list(words.values())
            out.append(f"  {cid}: {', '.join(some[:most])}{f' … and {len(some) - most} more' if len(some) > most else ''}")
    return ["Words of the pages that are not in the files. Another word for the same thing? Fine. A new fact? Then it is invented: take it out.", *out] if out else []


def look(c, most=60):
    """For Claude: words of the questions that are in no file of the student. One line for every module."""
    files, out, have = Files(c), [], _groups(c, c.questions.values())
    if (want := shares(c.profile)) and c.questions:
        n = sum(q["scene"] not in (None, "neutral") for q in c.questions.values())
        out.append(f"Scenes: {n} of {len(c.questions)} questions ({n / len(c.questions):.0%}, about 33% is right): " + ", ".join(f"{k} {have[k]} ({x:.0%} of them is right)" for k, x in want.items()) + ".")
    before = len(out)
    for module, path in written(c).items():
        words = {}
        for q in c.questions.values():
            if q["path"] == path:
                for w in files.strange(q):
                    words.setdefault(stem(w), (w, q["id"]))
        if words:
            some = [f"{w} ({q})" for w, q in words.values()]
            out.append(f"  {module}: {', '.join(some[:most])}{f' … and {len(some) - most} more' if len(some) > most else ''}")
    if len(out) > before:
        out.insert(before, "Words that are not in the files. Only from a scene? Fine. Something about the subject? Then it is invented: change the question.")
    return out
