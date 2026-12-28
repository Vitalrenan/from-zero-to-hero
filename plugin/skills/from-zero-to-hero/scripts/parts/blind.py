"""The second look at the questions: a sheet without the solutions. Somebody answers it from the files only, and the script compares."""
import random
import re

from . import answers
from .files import plain

LETTERS = "abcdefgh"
RULES = ("# Answer from the files of the course only: 2-raw-content and 3-course. Do not open 5-questions or 4-knowledge.",
         "# One line for every question, nothing else:",
         "#   choose one   simple-interest-m1: b            choose two   simple-interest-m2: a, d",
         "#   pairs        simple-interest-m3: 1c 2a 3b     order        simple-interest-m4: c a b",
         "#   write        simple-interest-m5: 1300",
         "# Hard questions (-h1, -h2 …) need a proof: the words in 2-raw-content (the files of the student) that make this option right, copied exactly. Several pieces: ` + ` between them",
         '#   for example  simple-interest-h1: b | "only on the starting amount" + "10% a year"',
         "#   Is one step only in your head and not in the files? Then there is no proof: `simple-interest-h1: ? the files do not say that …`",
         "# No option is right, two are right, or the files do not say it? Write the reason: `simple-interest-m1: ? both b and c`")


def order(q):
    """The options in an order that is always the same for this question. Pairs: the right side. Order: all steps."""
    some = {"pairs": [b for _, b in q["pairs"]], "order": q["order"]}.get(q["type"]) or q["right"] + [w["text"] for w in q["wrong"]]
    out = list(some)
    random.Random(q["id"]).shuffle(out)
    if q["type"] == "order" and out == some:
        out.reverse()
    return out


def solution(q):
    """What the line of a perfect student says: 'b', 'a d', '1c 2a 3b', 'c a b'."""
    at = lambda text: LETTERS[order(q).index(text)]
    if q["type"] == "pairs":
        return " ".join(f"{i}{at(b)}" for i, (_, b) in enumerate(q["pairs"], 1))
    if q["type"] == "order":
        return " ".join(map(at, q["order"]))
    return " ".join(sorted(map(at, q["right"])))


def sheet(c, some):
    out = [*RULES, ""]
    for q in some:
        out += [f"{q['id']}: {q['q']}"]
        if q["type"] == "picture":
            text = c.raw.get(q["picture"], {}).get("text", "")
            out += ["  In the picture: " + " ".join(re.findall(r"^> (?:Picture: ?)?(.*)$", text, re.M))]
        out += [f"  {i}. {a}" for i, (a, _) in enumerate(q["pairs"], 1)]
        if q["type"] not in ("word", "number"):
            out += [f"  {LETTERS[i]}) {x}" for i, x in enumerate(order(q))]
        out += [{"two": "  (choose two)", "pairs": "  (1 to its letter, 2 to its letter …)", "order": "  (the letters in the right order)",
                 "word": "  (write one word or name)", "number": "  (write the number)"}.get(q["type"], ""), ""]
    return [x for i, x in enumerate(out) if x or i and out[i - 1]]


def proof(q, said, pages):
    """What is wrong with the proof of a hard question, or None. `pages` = {address: text} of the raw content."""
    flat = lambda x: " ".join(re.findall(r"\w+", plain(x)))
    pieces = [x for x in (flat(y) for y in re.split(r"\s\+\s", said)) if x]
    if not pieces or max(len(x.split()) for x in pieces) < 3:
        return "no proof from the files"
    text = " | ".join(flat(v) for w, v in pages.items() if any(w == f or w.startswith(f + "-") for f in q["from"]))
    lost = [x for x in pieces if x not in text]
    return f"this is not on its pages: {lost[0][:80]}" if lost else None


def compare(some, text, pages=None):
    """(lines for Claude, number of the same answers, number of questions). With `pages`, hard questions need a proof, too."""
    given = {m[1]: m[2].strip() for m in re.finditer(r"^[\s*`-]*([a-z0-9-]+-[emh]\d+)[`*]*: *(.*)$", text, re.M)}
    out, same = [], 0
    for q in some:
        mine = given.get(q["id"])
        if mine is None:
            out.append(f"{q['path']}:{q['line']}  {q['id']}: no answer")
            continue
        mine, _, said = mine.partition("|")
        mine = mine.strip()
        if q["type"] in ("word", "number"):
            good, want = answers.typed(q, mine), " or ".join(q["answers"])
        else:
            want = solution(q)
            marks = re.findall(r"\d?[a-h](?![a-z])", mine.lower()) if not mine.startswith("?") else []
            good = (sorted(marks) if q["type"] in ("two", "pairs") else marks) == want.split()
        same += good
        if not good:
            out.append(f"{q['path']}:{q['line']}  {q['id']}: the file says {want}, the other answer is {mine}")
        elif pages is not None and q["level"] == "hard" and (wrong := proof(q, said, pages)):
            out.append(f"{q['path']}:{q['line']}  {q['id']}: {wrong}. If the files do not say it, it is invented: change the question")
    return out, same, len(some)
