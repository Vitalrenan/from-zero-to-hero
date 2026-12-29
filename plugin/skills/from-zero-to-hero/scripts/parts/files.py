"""Reads the text files of a course and checks their form.

A reader never stops at a mistake. It returns what it understood, and adds every problem to a list
with the file, the line number and what to do. The deeper checks (limits, circles, coverage) are in
other parts.
"""
import ast
import difflib
import json
import operator
import re
import unicodedata
from collections import namedtuple
from datetime import date, datetime
from pathlib import Path

from . import draw, formula

FORMAT = 1
LANGUAGES = ("en", "es", "pt-BR")
GOALS = ("exam", "school", "work", "curiosity")
MINUTES = {10: 15, 20: 30, 30: 45}                                          # minutes a day -> questions a day
BLOCKS = {300: 60, 420: 120, 720: 180}                                      # seconds of a focus block -> seconds of the break after it
KT_TYPES = ("fact", "concept", "how-to", "choice")
BLOOM = {"easy": ("remember", "understand"), "medium": ("apply", "analyze"), "hard": ("analyze", "evaluate")}
QUESTION_TYPES = ("one", "two", "pairs", "order", "number", "word", "picture")
ASSETS = Path(__file__).resolve().parents[2] / "assets"
DIAGRAMS = ("illustration", "branch", "boxes", "timeline", "cycle", "steps", "table", "tree", "bars", "lines", "picture", "pair")
EXAMS = ("module", "final", "mock", "retake")

ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
QUESTION_ID = rf"{ID}-[emh]\d+"
SOURCE = r"S\d{2,3}"
PAGE = SOURCE + r"(?:-p\d+|-sheet-[^\s|,·]+)?"
CLASS = r"M\d{2}-C\d{2}"

Problem = namedtuple("Problem", "file line text")


def near(word, words):
    """' Did you mean …?' for a wrong name."""
    hit = difflib.get_close_matches(str(word), [str(w) for w in words], 1, .6)
    return f" Did you mean `{hit[0]}`?" if hit else ""


class File:
    """One text file: its lines, and a way to complain about them."""

    def __init__(self, path, problems, root=None):
        self.path, self.problems = Path(path), problems
        try:
            self.name = self.path.relative_to(root).as_posix() if root else self.path.name
        except ValueError:
            self.name = self.path.name
        self.text = ""
        try:
            self.text = self.path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError as e:
            line = self.path.read_bytes()[:e.start].count(b"\n") + 1
            self.bad(line, "is not saved as UTF-8. Save the file again as UTF-8.")
        except OSError as e:
            self.bad(0, f"cannot be opened: {e.strerror}.")
        self.lines = self.text.split("\n")

    def bad(self, line, text):
        self.problems.append(Problem(self.name, line, text))

    def json(self):
        try:
            return json.loads(self.text)
        except json.JSONDecodeError as e:
            self.bad(e.lineno, f"is not valid JSON: {e.msg}.")

    def key_line(self, key):
        """The line of "key": in a JSON file."""
        for n, line in enumerate(self.lines, 1):
            if f'"{key}"' in line:
                return n
        return 1

    def front(self, needed, optional=()):
        """The block between --- and --- at the top. Returns (values, number of the next line)."""
        if not self.lines or self.lines[0].strip() != "---":
            self.bad(1, "must start with a line `---`.")
            return {}, 1
        got, n = {}, 2
        for n, line in enumerate(self.lines[1:], 2):
            if line.strip() == "---":
                break
            if not line.strip():
                continue
            m = re.match(r"([a-z_]+):\s*(.*)$", line)
            if not m or m[1] not in (*needed, *optional):
                word = line.split(":")[0]
                self.bad(n, f"`{word}` is not known here. Known: {', '.join((*needed, *optional))}.{near(word, (*needed, *optional))}")
            else:
                got[m[1]] = m[2].strip()
        else:
            self.bad(len(self.lines), "the block at the top has no closing line `---`.")
        for k in needed:
            if not got.get(k):
                self.bad(1, f"the line `{k}:` is missing at the top.")
        return got, n + 1

    def rest(self, start):
        """(number, line without spaces at the end) from this line on."""
        return [(n, line.rstrip()) for n, line in enumerate(self.lines, 1) if n >= start]


def plain(text):
    """'Fábricas' -> 'fabricas': to compare words."""
    return "".join(x for x in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(x))


def split(text, sep="|"):
    return [x.strip() for x in text.split(sep)]


def ids(f, n, text, pattern, what):
    """`a, b, c` -> [a, b, c], and complains about wrong ones."""
    out = []
    for x in filter(None, split(text, ",")):
        if re.fullmatch(pattern, x):
            out.append(x)
        else:
            f.bad(n, f"`{x}` is not {what}.")
    return out


def pages(f, n, text):
    """`S01-p1 to S01-p14, S02-sheet-Savings` -> every single page."""
    out = []
    for x in filter(None, split(text, ",")):
        m = re.fullmatch(rf"({SOURCE})-p(\d{{1,6}}) to (?:({SOURCE})-)?p(\d{{1,6}})", x)
        if m and m[3] in (None, m[1]) and int(m[2]) <= int(m[4]) < int(m[2]) + 10_000:    # no file is larger, and a typing error must not take minutes
            out += [f"{m[1]}-p{i}" for i in range(int(m[2]), int(m[4]) + 1)]
        elif re.fullmatch(PAGE, x):
            out.append(x)
        else:
            f.bad(n, f"`{x}` is not a source page. Write it like S01-p12, S01-p1 to S01-p9, S02-sheet-Name or S03.")
    return out


def day(text):
    try:
        return date.fromisoformat(text) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(text)) else None
    except ValueError:
        return None


def minutes(f, n, text):
    m = re.fullmatch(r"(\d+)(?: min)?", text)
    if m and 1 <= int(m[1]) <= 60:
        return int(m[1])
    f.bad(n, f"`{text}` is not a time. Write it like `12 min`.")


# course.json, profile.json

def read_course(path, problems, root=None):
    """A wrong value is a problem, and then a safe one takes its place. So nothing after this has to ask for the type."""
    f = File(path, problems, root)
    d = f.json()
    if d is None:
        return {}
    if not isinstance(d, dict):
        f.bad(1, "must be one block { … }.")
        return {}
    rules = {   # name: (test, what it must be, value after a mistake)
        "format": (lambda v: v == FORMAT, f"must be {FORMAT}", FORMAT),
        "name": (lambda v: isinstance(v, str) and v.strip(), "must be the name of the course", "?"),
        "language": (lambda v: v is None or v in LANGUAGES, "must be en, es or pt-BR (null until the files are read)", None),
        "goal": (lambda v: v in GOALS, f"must be one of {', '.join(GOALS)}", "curiosity"),
        "exam_date": (lambda v: v is None or day(v), "must be a day like 2027-03-14, or null", None),
        "minutes_a_day": (lambda v: v in tuple(MINUTES), "must be 10, 20 or 30", 20),
        "port": (lambda v: type(v) is int and 1024 <= v <= 65535, "must be a number from 1024 to 65535", 8770),
        "approved": (lambda v: v is None or day(v), "must be the day when the student said yes to the syllabus, or null", None)}
    for k, (good, text, safe) in rules.items():
        if k not in d and k != "approved":
            f.bad(1, f"`{k}` is missing. It {text}.")
        elif k in d and not good(d[k]):
            f.bad(f.key_line(k), f"`{k}` {text}. Now it is {json.dumps(d[k], ensure_ascii=False)}.")
        d[k] = d[k] if k in d and good(d[k]) else safe
    for k in d:
        if k not in rules:
            f.bad(f.key_line(k), f"`{k}` is not known here.{near(k, rules)}")
    return d


ANSWERS = ("career", "hobbies", "lives", "dream", "interests")                # `interests`: only in courses from before 1.1


def answers(profile):
    """{name of an answer: "career", "hobbies", "places" or "interests"}, without the older ones in `before`"""
    group = {"lives": "places", "dream": "places"}
    return {x if isinstance(x, str) else x["name"]: group.get(k, k) for k in ANSWERS for x in profile.get(k, [])}


def read_profile(path, problems, root=None):
    """No file, or an empty one, is a neutral course."""
    if not Path(path).exists() or not Path(path).read_text("utf-8", "replace").strip():
        return {}
    f = File(path, problems, root)
    d = f.json()
    if not isinstance(d, dict):
        if d is not None:
            f.bad(1, "must be one block { … }.")
        return {}
    names = []
    for k, most in (("career", 2 if "interests" in d else 1), ("hobbies", 3), ("lives", 1), ("dream", 2), ("interests", 5)):
        if k == "interests" and k not in d:
            continue
        short = k in ("career", "lives", "dream")                           # only a name
        v, d[k] = d.get(k, []), []                                          # only the good answers come back
        if not isinstance(v, list):
            f.bad(f.key_line(k), f"`{k}` must be a list [ … ].")
            continue
        if len(v) > most:
            f.bad(f.key_line(k), f"`{k}` has {len(v)} answers. Keep {most} at most, the ones with * first.")
        for x in v:
            if short:
                x = {"name": x, "level": "deep"} if isinstance(x, str) else {}
            if not isinstance(x, dict) or not isinstance(x.get("name"), str) or not x["name"].strip() or x.get("level") not in ("deep", "light"):
                like = '"nurse"' if k == "career" else '"Lima, Peru"' if short else '{"name": "music", "level": "deep"}, with the level deep or light'
                f.bad(f.key_line(k), f"every answer in `{k}` looks like {like}.")
            else:
                names.append(x["name"])
                d[k].append(x["name"] if short else x)
                for extra in set(x) - {"name", "level", "detail"}:
                    f.bad(f.key_line(extra), f"`{extra}` is not known here.{near(extra, ('name', 'level', 'detail'))}")
    if "before" in d and not (isinstance(d["before"], list) and all(isinstance(x, str) and x.strip() for x in d["before"])):
        f.bad(f.key_line("before"), '`before` has the names of older answers, like ["cooking"]. Texts that use them can stay.')
        d["before"] = []
    names += d.get("before", [])
    if d.get("theme") and d["theme"] not in names:
        f.bad(f.key_line("theme"), f"`theme` is not one of the answers.{near(d['theme'], names)}")
        d["theme"] = None
    for k in d:
        if k not in (*ANSWERS, "theme", "before"):
            f.bad(f.key_line(k), f"`{k}` is not known here.{near(k, (*ANSWERS, 'theme', 'before'))}")
    return d


# 2-raw-content

def read_raw(path, problems, root=None):
    """One raw file -> {"source", "file", "language", "pages": {address: {"title", "text", "line"}}}"""
    f = File(path, problems, root)
    top, start = f.front(("source", "file", "language", "fingerprint"), ("pages",))
    m = re.fullmatch(rf"({SOURCE})(-part-\d{{2,3}})?\.md", f.path.name)
    if not m:
        f.bad(1, "the file name must look like S01-part-01.md or S03.md.")
    elif top.get("source") and top["source"] != m[1]:
        f.bad(2, f"`source: {top['source']}` does not fit the file name.")
    if top.get("language") and top["language"] not in (*LANGUAGES, "?"):
        f.bad(2, f"`language: {top['language']}` must be en, es, pt-BR or ? (not sure).")
    out, now = {}, None
    for n, line in f.rest(start):
        m = re.match(r"## (\S+)(?: · (.*))?$", line)
        if m:
            now = m[1]
            if not re.fullmatch(PAGE, now) or not now.startswith(top.get("source", "S")):
                f.bad(n, f"`{now}` is not a page of this source. Write it like `## {top.get('source', 'S01')}-p12 · Title`.")
            elif now in out:
                f.bad(n, f"`{now}` appears twice.")
            out[now] = {"title": m[2] or "", "text": "", "line": n}
        elif now:
            out[now]["text"] += line + "\n"
        elif line.strip():
            f.bad(n, "text before the first page. Every text belongs to a page `## S01-p1 · Title`.")
    if not out:
        f.bad(len(f.lines), "has no page.")
    return {**top, "pages": out}


REPORT = ("text ✔", "picture ✔", "photo ✔", "picture: later", "skipped: ", "not readable: ", "ask: ")


def read_report(path, problems, root=None):
    f = File(path, problems, root)
    out = {}
    for n, line in f.rest(1):
        if not line.strip() or line.startswith("#"):
            continue
        where, *facts = split(line)
        if not re.fullmatch(PAGE, where):
            f.bad(n, f"`{where}` is not a page. Write it like S01-p12.")
            continue
        if where in out:
            f.bad(n, f"`{where}` appears twice.")
        name = facts.pop(0) if re.fullmatch(SOURCE, where) and facts else None
        for x in facts:
            if x in LANGUAGES or name and re.fullmatch(r"\d+ (page|slide|sheet|part)s?|\?", x):
                continue
            if not x.startswith(REPORT):
                f.bad(n, f"`{x}` is not known here. Known: {', '.join(r.strip() for r in REPORT)}.")
        if not facts:
            f.bad(n, f"`{where}` has no result. Write `text ✔`, `picture ✔` or `skipped: why`.")
        out[where] = {"file": name, "facts": facts, "line": n}
    return out


# 3-course

def read_index(path, problems, root=None):
    f = File(path, problems, root)
    top, start = f.front(("course", "language", "for", "before"))
    out = {**top, "goals": [], "modules": [], "not_included": [], "line": start}    # goals: {"text", "line"}, not_included: also "from"
    if top.get("language") and top["language"] not in LANGUAGES:
        f.bad(3, f"`language: {top['language']}` must be en, es or pt-BR.")
    place = part = None
    for n, line in f.rest(start):
        if not line.strip():
            continue
        m = re.match(r"# (M\d{2}) (.+?)(?: \| (.+))?$", line)
        if m:
            want = f"M{len(out['modules']) + 1:02}"
            if m[1] != want:
                f.bad(n, f"the module is `{m[1]}`, but the next number is {want}.")
            if not m[3]:
                f.bad(n, "the source pages are missing: `# M01 Title | S01-p1 to S01-p9`.")
            place, part = {"id": m[1], "title": m[2], "from": pages(f, n, m[3] or ""), "classes": [], "parts": [], "line": n}, None
            out["modules"].append(place)
        elif re.match(r"## ", line):
            m = re.match(r"## (M\d{2}-[A-Z]) (.+)$", line)
            if not m or not isinstance(place, dict) or not m[1].startswith(place["id"]):
                f.bad(n, "a submodule looks like `## M01-A Title`, inside its module.")
            else:
                part = m[1]
                place["parts"].append({"id": part, "title": m[2]})
        elif line in ("# Goals", "# Not included"):
            place = "goals" if line == "# Goals" else "not_included"
        elif line.startswith("# "):
            f.bad(n, f"`{line}` is not known here. Known: # Goals, # M01 Title | pages, # Not included.{near(line, ('# Goals', '# Not included'))}")
            place = None
        elif line.startswith("- ") and place == "goals":
            out["goals"].append({"text": line[2:].strip(), "line": n})
        elif line.startswith("- ") and place == "not_included":
            text, _, where = line[2:].partition("|")
            out["not_included"].append({"text": text.strip(), "from": pages(f, n, where), "line": n})
        elif line.startswith("- ") and isinstance(place, dict):
            p = split(line[2:])
            if len(p) != 3 or not re.fullmatch(r"C\d{2}", p[0]) or not p[1]:
                f.bad(n, "a class looks like `- C01 | Title | 12 min`.")
                continue
            want = f"C{len(place['classes']) + 1:02}"
            if p[0] != want:
                f.bad(n, f"the class is `{p[0]}`, but the next number is {want}.")
            place["classes"].append({"id": f"{place['id']}-{p[0]}", "title": p[1], "minutes": minutes(f, n, p[2]), "part": part, "line": n})
        elif place is not None:
            f.bad(n, "is not a line of the syllabus. Every point starts with `- `.")
    if not out["goals"]:
        f.bad(start, "has no goals. Write `# Goals` and one line `- …` for each.")
    if not out["modules"]:
        f.bad(start, "has no module.")
    for m in out["modules"]:
        if not m["classes"]:
            f.bad(m["line"], f"module {m['id']} has no class.")
    return out


def icons():
    """The icons that a page can use: {name: shapes}."""
    if not icons.known:
        icons.known = json.loads((ASSETS / "icons.json").read_text("utf-8"))
    return icons.known


icons.known = {}


def read_journey(path, problems, root=None):
    f = File(path, problems, root)
    out = {"theme": None, "names": None, "goal": "", "icons": [], "lines": {}, "at": {}, "where": {}}
    for n, line in f.rest(1):
        if not line.strip():
            continue
        m = re.match(r"(theme|goal|icons): *(.+)$", line)
        p = split(line)
        if m:
            out["where"][m[1]] = n
        if m and m[1] == "goal":
            out["goal"] = m[2]
        elif m and m[1] == "icons":                                         # the world of the student: the theme first
            out["icons"] = split(m[2], ",")
            for x in out["icons"]:
                if x not in icons():
                    f.bad(n, f"`{x}` is not an icon.{near(x, icons()) or ' All names are in assets/icons.json.'}")
        elif m:
            p = split(m[2])
            if p == ["neutral"]:
                out["theme"] = "neutral"
            elif len(p) == 4 and all(p):
                out["theme"], out["names"] = p[0], dict(zip(("module", "class", "exam"), p[1:]))
            else:
                f.bad(n, "looks like `theme: Music | Album | Track | Concert`, or `theme: neutral`.")
        elif len(p) == 2 and p[1] and re.fullmatch(rf"{CLASS}|M\d{{2}}", p[0]):
            if p[0] in out["lines"]:
                f.bad(n, f"`{p[0]}` appears twice.")
            out["lines"][p[0]], out["at"][p[0]] = p[1], n
        else:
            f.bad(n, "looks like `M01-C01 | one line in the world of the student`.")
    for k in ("theme", "goal"):
        if not out[k]:
            f.bad(1, f"the line `{k}:` is missing.")
    return out


TOPIC = ("kt", "uses", "from", "idea", "diagram", "picture", "formula", "code", "exercise", "more", "world", "differs")


def _diagram(f, n, text):
    kind, *parts = split(text)
    if kind not in DIAGRAMS:
        f.bad(n, f"`{kind}` is not a diagram. Known: {', '.join(DIAGRAMS)}.{near(kind, DIAGRAMS)}")
    return {"kind": kind, "parts": parts, "line": n}


def read_class(path, problems, root=None):
    f = File(path, problems, root)
    top, start = f.front(("class", "goal", "minutes"))
    out = {"class": top.get("class", ""), "goal": top.get("goal", ""), "chapters": [], "overview": None, "line": start,
           "minutes": minutes(f, 4, top["minutes"]) if top.get("minutes") else None}
    if not re.fullmatch(rf"C\d{{2}}-{ID}\.md", f.path.name):
        f.bad(1, "the file name must look like C02-simple-and-compound-interest.md.")
    chapter = topic = None

    def close(t):
        for k in ("kt", "from", "idea") if t else ():
            if not t.get(k) and not (k == "kt" and t.get("uses")):          # a second page about ideas that are known already
                f.bad(t["line"], f"the page `{t['title']}` has no line `{k}:`.")

    for n, line in f.rest(start):
        if not line.strip():
            continue
        m = re.match(r"([a-z]+):\s*(.*)$", line)
        if line.startswith("## "):
            close(topic)
            topic = {"title": line[3:].strip(), "bullets": [], "line": n}
            if chapter is None:
                f.bad(n, "a page needs a chapter `# Title` before it.")
                chapter = {"title": "", "topics": [], "done": None, "line": n}
                out["chapters"].append(chapter)
            chapter["topics"].append(topic)
        elif line.startswith("# "):
            close(topic)
            topic, chapter = None, {"title": line[2:].strip(), "topics": [], "done": None, "line": n}
            out["chapters"].append(chapter)
        elif m and m[1] == "overview":
            out["overview"] = _diagram(f, n, m[2])
        elif m and m[1] == "done" and chapter:
            chapter["done"] = m[2]
        elif topic is None:
            f.bad(n, "belongs to no page. A page starts with `## Title`.")
        elif line.startswith("- "):
            topic["bullets"].append(line[2:].strip())
        elif line.startswith("  ") and topic.get("code") is not None:
            topic["code"] += "\n" + line[2:]
        elif m and m[1] in TOPIC:
            k, v = m[1], m[2].strip()
            if k in topic:
                f.bad(n, f"`{k}:` appears twice on this page.")
            if k in ("kt", "uses"):
                v = ids(f, n, v, ID, "the id of a KT (small letters, numbers and -)")
            elif k == "from":
                v = pages(f, n, v)
            elif k == "exercise":
                v = ids(f, n, v, QUESTION_ID, "the id of a question, like compound-interest-e1")
            elif k == "diagram":
                v = _diagram(f, n, v)
            elif k == "world":
                p = split(v)
                if len(p) != 2 or not all(p):
                    f.bad(n, "looks like `world: perfumes | A perfume shop saves 1,000.`")
                v = {"name": p[0], "text": p[-1]}
            topic[k], topic.setdefault("at", {})[k] = v, n
        else:
            word = (line.split(":")[0].split() or [":"])[0]
            f.bad(n, f"`{word}` is not known here. Known: {', '.join(TOPIC)}, - bullet.{near(word, TOPIC)}")
    close(topic)
    if not any(c["topics"] for c in out["chapters"]):
        f.bad(start, "has no page. A page starts with `## Title`.")
    return out


# 4-knowledge

def read_kts(path, problems, root=None):
    """kt.txt -> {id: {"name", "type", "needs", "vs", "with", "home", "line", "retired"}}. `home` = the class in the last line `# M01-C02`"""
    f = File(path, problems, root)
    out, retired, home = {}, False, None
    for n, line in f.rest(1):
        if line.startswith("#"):
            retired = retired or line[1:].strip().lower() == "retired"
            if m := re.match(rf"#+\s*({CLASS})\b", line):
                home = m[1]
            elif re.match(r"#+\s*M\d", line):
                f.bad(n, "a class looks like `# M01-C02`.")
            continue
        if not line.strip():
            continue
        p = split(line)
        if len(p) != 6:
            f.bad(n, f"has {len(p)} fields. It needs 6: id | name | type | needs | vs | with (empty is fine).")
            p = (p + [""] * 6)[:6]
        if not re.fullmatch(ID, p[0]) or re.fullmatch(QUESTION_ID, p[0]):
            f.bad(n, f"`{p[0]}` is not a good id. Use small letters, numbers and -, and no ending like -m1.")
            continue
        if p[0] in out:
            f.bad(n, f"`{p[0]}` appears twice (first in line {out[p[0]]['line']}).")
            continue
        if not p[1]:
            f.bad(n, f"`{p[0]}` has no name.")
        if p[2] not in KT_TYPES:
            f.bad(n, f"`{p[2]}` is not a type. Known: {', '.join(KT_TYPES)}.{near(p[2], KT_TYPES)}")
        out[p[0]] = {"name": p[1], "type": p[2], "home": None if retired else home, "line": n, "retired": retired,
                     **{k: ids(f, n, v, ID, "the id of a KT") for k, v in zip(("needs", "vs", "with"), p[3:])}}
    for k, x in out.items():
        for rel in ("needs", "vs", "with"):
            for other in x[rel]:
                if other == k:
                    f.bad(x["line"], f"`{k}` names itself in `{rel}`.")
                elif other not in out:
                    f.bad(x["line"], f"`{rel}` names `{other}`, and this KT does not exist.{near(other, out)}")
    if not out:
        f.bad(1, "has no KT.")
    return out


def read_compare(path, problems, root=None):
    f = File(path, problems, root)
    out, now = [], None
    for n, line in f.rest(1):
        if not line.strip():
            continue
        m = re.match(rf"({ID}) vs ({ID}) \| (.+)$", line)
        w = re.match(r"(same|differs|remember): *(.+)$", line)
        if m:
            now = {"kts": (m[1], m[2]), "from": pages(f, n, m[3]), "same": None, "differs": [], "remember": None, "line": n}
            out.append(now)
        elif w and now:
            if w[1] == "differs":
                p = split(w[2])
                if len(p) != 3 or not all(p):
                    f.bad(n, "looks like `differs: what | first KT | second KT`.")
                now["differs"].append(p)
            else:
                now[w[1]] = w[2]
        else:
            f.bad(n, "looks like `a vs b | S01-p1`, then `same:`, `differs:` and `remember:`.")
    for x in out:
        if not (x["same"] and x["differs"] and x["remember"]):
            f.bad(x["line"], f"`{' vs '.join(x['kts'])}` needs the lines same, differs and remember.")
    return out


# 5-questions

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}


def calculate(text):
    """`1000 * 1.10 ** 3` -> 1331.0. Only numbers and + - * / ** ( )."""
    def go(x):
        if isinstance(x, ast.Constant) and type(x.value) in (int, float):
            return x.value
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, (ast.USub, ast.UAdd)):
            return -go(x.operand) if isinstance(x.op, ast.USub) else go(x.operand)
        if isinstance(x, ast.BinOp) and type(x.op) in OPS:
            a, b = go(x.left), go(x.right)
            if isinstance(x.op, ast.Pow) and (abs(b) > 1000 or abs(a) > 1e6):
                raise ValueError("the number is too large")
            return OPS[type(x.op)](a, b)
        raise ValueError("only numbers and + - * / ** ( ) are allowed")
    return go(ast.parse(text.strip(), mode="eval").body)


def read_questions(path, problems, root=None):
    f = File(path, problems, root)
    out, kt, few, q = [], "", None, None                                    # few = None: no `# KT` was there yet

    def close(q):
        if q:
            _check_question(f, q)

    for n, line in f.rest(1):
        if not line.strip():
            continue
        m = re.match(r"([a-z]+): *(.+)$", line)
        if line.startswith("# "):
            close(q)
            q, (kt, few) = None, (split(line[2:]) + [""])[:2]
            if few and not re.match(r"few: \S.{9}", few):
                f.bad(n, "looks like `# compound-interest`, or `# compound-interest | few: why the files give fewer hard questions`.")
            if not re.fullmatch(ID, kt):
                f.bad(n, f"`{kt}` is not the id of a KT.")
        elif m and m[1] == "id":
            close(q)
            p = split(m[2])
            if few is None and (home := re.sub(r"-[emh]\d*$", "", p[0])) != kt:      # the id names the KT, too: one message for every KT, and no false ones after it
                kt = home
                f.bad(n, f"`{p[0]}` stands under no KT. Write the KT above its questions: `# {kt}`.")
            q = {"id": p[0], "line": n, "type": "one", "scene": None, "words": [], "few": bool(few), "kts": [kt], "exam": False, "q": "",
                 "right": [], "wrong": [], "pairs": [], "order": [], "answers": [], "near": 0, "why": "", "calc": None}
            out.append(q)
            if len(p) != 4:
                f.bad(n, "looks like `id: compound-interest-m1 | medium | apply | S01-p12`.")
                p = (p + [""] * 4)[:4]
            q["level"], q["bloom"], q["from"] = p[1], p[2], pages(f, n, p[3])
        elif q is None:
            f.bad(n, "belongs to no question. A question starts with `id: …`.")
        elif m and m[1] in ("visual", "mistake"):
            spec = m[2].strip()
            target = q
            if m[1] == "mistake":
                option, sep, spec = spec.partition("|")
                target = next((w for w in q["wrong"] if w["text"] == option.strip()), None)
                if not sep or target is None:
                    f.bad(n, "Use mistake: exact text of an earlier wrong option | diagram.")
                    continue
            if "visual" in target:
                f.bad(n, "Only one visual per explanation or wrong option.")
                continue
            visual = _diagram(f, n, spec)
            if visual["kind"] == "picture":
                f.bad(n, "Use a self-contained diagram in feedback, not a source picture.")
            elif visual["kind"] in DIAGRAMS:
                target["visual"] = visual
        elif m and m[1] in ("type", "scene", "kts", "exam", "calc", "picture"):
            k, v = m[1], m[2].strip()
            if k == "type" and v not in QUESTION_TYPES:
                f.bad(n, f"`{v}` is not a type of question. Known: {', '.join(QUESTION_TYPES)}.{near(v, QUESTION_TYPES)}")
            elif k == "scene":
                v, *q["words"] = split(v)
            elif k == "kts":
                v = ids(f, n, v, ID, "the id of a KT")
                if v[:1] != [kt]:
                    f.bad(n, f"the first KT must be the main one: `{kt}`.")
                    v = [kt] + [x for x in v if x != kt]
            elif k == "exam":
                if v != "yes":
                    f.bad(n, "`exam:` can only be `yes`. Leave the line out for other questions.")
                v = v == "yes"
            elif k == "calc":
                _calc(f, n, v)
            q[k] = v
        elif line.startswith("? "):
            if q["q"]:
                f.bad(n, "this question has two lines with `?`. Continue a long text in the next line, with 2 spaces.")
            q["q"] = line[2:].strip()
        elif line.startswith("  ") and q["why"]:
            q["why"] += " " + line.strip()
        elif line.startswith("  ") and q["q"] and not (q["right"] or q["wrong"]):
            q["q"] += " " + line.strip()
        elif line.startswith("+ "):
            q["right"].append(line[2:].strip())
        elif line.startswith("- "):
            who, bar, text = line[2:].partition("|")
            if not bar or not text.strip() or not re.fullmatch(ID, who.strip()):
                f.bad(n, "a wrong option names the KT behind the error: `- simple-interest | 1,300`, or `- self | 1,100`.")
            q["wrong"].append({"kt": who.strip() if bar and who.strip() != kt else "self", "text": (text if bar else who).strip(), "line": n})
        elif line.startswith("= "):
            left, two, right = line[2:].partition("::")
            if two:
                q["pairs"].append((left.strip(), right.strip()))
            else:
                q["answers"].append(line[2:].strip())
        elif re.match(r"~ ?[\d.]+$", line):
            q["near"] = float(line[1:])
        elif re.match(r"\d+ \S", line):
            q["order"].append(line.split(" ", 1)[1].strip())
        elif line.startswith("! "):
            q["why"] = line[2:].strip()
        else:
            f.bad(n, "is not a line of a question. Known: id, type, scene, kts, exam, picture, ?, +, -, =, ~, 1 2 3, !, visual, mistake, calc.")
    close(q)
    seen = {}
    for q in out:
        if q["id"] in seen:
            f.bad(q["line"], f"`{q['id']}` appears twice (first in line {seen[q['id']]}).")
        seen.setdefault(q["id"], q["line"])
    return out


def _calc(f, n, text):
    left, eq, right = text.rpartition("=")
    try:
        got, want = calculate(left), calculate(right)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError) as e:
        f.bad(n, f"cannot be calculated: {e if isinstance(e, ValueError) else 'write it like 1000 * 1.10 ** 3 = 1331'}.")
        return
    if abs(got - want) > max(.005, abs(want) * 1e-6):
        f.bad(n, f"the result is {got:.10g}, not {want:.10g}.")


def _check_question(f, q):
    n, bad = q["line"], lambda text: f.bad(q["line"], text)
    m = re.fullmatch(rf"({ID})-([emh])\d+", q["id"])
    if not m:
        bad(f"`{q['id']}` is not the id of a question. It is the KT, then -e1, -m1 or -h1.")
    elif m[1] != q["kts"][0] and q["kts"][0]:
        bad(f"`{q['id']}` is under the KT `{q['kts'][0]}`. Both must be the same.")
    if q["level"] not in BLOOM:
        bad(f"`{q['level']}` is not a level. Known: easy, medium, hard.")
    else:
        if m and m[2] != q["level"][0]:
            bad(f"the id says -{m[2]}, but the level is {q['level']}.")
        if q["bloom"] not in BLOOM[q["level"]]:
            bad(f"`{q['bloom']}` does not fit {q['level']}. Use {' or '.join(BLOOM[q['level']])}.")
    if not q["from"]:
        bad("has no source page.")
    for k, text in (("q", "a question `? …`"), ("why", "feedback `! …`"), ("scene", "a line `scene:` (neutral, or an answer from profile.json)")):
        if not q[k]:
            bad(f"`{q['id']}` has no {text}.")
    r, w = len(q["right"]), len(q["wrong"])
    want = {"one": (1, 3), "two": (2, 3), "picture": (1, 3)}.get(q["type"])
    if want and (r, w) != want:
        bad(f"`{q['id']}` has {r} right and {w} wrong options. It needs {want[0]} with `+` and {want[1]} with `-`.")
    if q["type"] == "pairs" and not 3 <= len(q["pairs"]) <= 5:
        bad(f"`{q['id']}` needs 3 to 5 lines like `= left :: right`.")
    if q["type"] == "order" and len(q["order"]) < 3:
        bad(f"`{q['id']}` needs 3 or more lines like `1 first`, `2 second`, in the right order.")
    if q["type"] in ("number", "word") and not q["answers"]:
        bad(f"`{q['id']}` needs the answer: `= 1331`.")
    if q["type"] == "picture" and not q.get("picture"):
        bad(f"`{q['id']}` needs the page of its picture: `picture: S01-p12`.")
    options = [" ".join(x.split()) for x in q["right"] + [x["text"] for x in q["wrong"]]]        # capitals count: CO is not Co, F(b) is not f(b)
    if len(set(options)) != len(options):
        bad(f"`{q['id']}` has the same option twice.")


def read_exams(path, problems, root=None):
    f = File(path, problems, root)
    out, now = [], None
    for n, line in f.rest(1):
        if not line.strip():
            continue
        if line.startswith("# "):
            p = split(line[2:])
            now = {"id": p[0], "kind": p[1] if len(p) > 1 else "", "of": p[2] if len(p) > 2 else "", "parts": [], "line": n}
            if len(p) != 4 or not re.fullmatch(r"(M\d{2}|final|mock)-(exam|retake)\d+", p[0]) or p[1] not in EXAMS \
                    or not re.fullmatch(r"M\d{2}|all", p[2]) or not day(p[3]):
                f.bad(n, "looks like `# M01-exam1 | module | M01 | 2027-01-08`. Kinds: " + ", ".join(EXAMS) + ".")
            else:
                now["day"] = p[3]
            out.append(now)
        elif line.startswith("part: ") and now:
            part = ids(f, n, line[6:], QUESTION_ID, "the id of a question")
            if not 1 <= len(part) <= 15:
                f.bad(n, f"this part has {len(part)} questions. A part has 15 at most.")
            now["parts"].append({"questions": part, "line": n})
        else:
            f.bad(n, "looks like `part: compound-interest-m4, same-unit-m3`.")
    for x in out:
        if not x["parts"]:
            f.bad(x["line"], f"`{x['id']}` has no part.")
    return out


GUIDE = ("looks like `# Exam guide | S05-p2`, then `questions: 65`, `minutes: 130`, `pass: 70%`, and one line for every subject: "
         "`30% | Name of a subject | M01, compound-interest`.")


def read_guide(path, problems, root=None):
    """5-questions/guide.txt: the size and the weights of the real exam, when the files of the student say them."""
    f = File(path, problems, root)
    head = re.fullmatch(r"# Exam guide \| (.+)", f.lines[0].strip()) if f.text else None
    out = {"questions": 0, "minutes": None, "pass": None, "parts": [], "from": ids(f, 1, head[1], PAGE, "a page of the raw content, like S05-p2") if head else [], "line": 1}
    if not head:
        f.bad(1, GUIDE)
        return None
    for n, line in f.rest(2):
        line = line.strip()
        if not line:
            continue
        if m := re.fullmatch(r"(questions|minutes): *(\d+)", line):
            out[m[1]] = int(m[2])
        elif m := re.fullmatch(r"pass: *(\d+(?:[.,]\d+)?) ?%", line):
            out["pass"] = float(m[1].replace(",", ".")) / 100
        elif m := re.fullmatch(r"(\d+(?:[.,]\d+)?) ?% \| ([^|]+) \| ([^|]+)", line):
            out["parts"].append({"share": float(m[1].replace(",", ".")), "name": m[2].strip(), "names": ids(f, n, m[3], rf"M\d\d(-C\d\d)?|{ID}", "a module, a class or a KT"), "line": n, "kts": []})
        else:
            f.bad(n, "looks like `questions: 65`, `minutes: 130`, `pass: 70%` or `30% | Name of a subject | M01, compound-interest`.")
    if not 1 <= out["questions"] <= 300:
        f.bad(1, "has no line `questions: 65`: how many questions the real exam has.")
    if out["parts"] and abs(sum(p["share"] for p in out["parts"]) - 100) > 1:
        f.bad(out["parts"][0]["line"], f"the subjects have {sum(p['share'] for p in out['parts']):g}% together, not 100%.")
    if not out["parts"]:
        f.bad(1, "has no subject. " + GUIDE)
    return out if out["parts"] and 1 <= out["questions"] <= 300 else None


# progress (only the scripts write there)

def _at(v):
    try:
        return 2000 <= datetime.fromisoformat(v).year < 2200 and "T" in v    # year 1 of a damaged file has no time zone
    except (TypeError, ValueError):
        return False


def _number(v):
    return type(v) in (int, float) and 0 <= v < 1e9


PAGE_LINE = {"at": _at, "type": lambda v: v == "page", "topic": lambda v: re.fullmatch(ID, str(v)), "seconds": _number, "expected": _number}
ANSWER_LINE = {"at": _at, "type": lambda v: v == "answer", "place": lambda v: v in ("class", "review", "exam", "again"),
               "question": lambda v: re.fullmatch(QUESTION_ID, str(v)), "right": lambda v: type(v) is bool,
               "seconds": _number, "expected": _number}


MORE = {"active": _number, "elapsed": _number, "focus": _number, "recordedAt": _at, "attemptId": lambda v: isinstance(v, str), "class": lambda v: isinstance(v, str),      # newer lines have them
        "gym": lambda v: v is True,
        "level": lambda v: v in tuple(BLOOM), "part": lambda v: type(v) is int, "kts": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)}


def _lines(f, check):
    out = []
    for n, line in f.rest(1):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError as e:
            f.bad(n, f"is not valid JSON: {e.msg}.")
            continue
        wrong = check(d) if isinstance(d, dict) else ["{ … }"]
        if wrong:
            f.bad(n, f"these values are missing or wrong: {', '.join(wrong)}.")
        else:
            out.append(d)
    return out


def read_history(path, problems, root=None):
    def check(d):
        rules = PAGE_LINE if d.get("type") == "page" else ANSWER_LINE
        wrong = [k for k, good in rules.items() if k not in d or not good(d[k])] + [k for k, good in MORE.items() if k in d and not good(d[k])]
        if d.get("type") == "answer" and d.get("place") == "exam" and not d.get("exam"):
            wrong.append("exam")
        return wrong
    return _lines(File(path, problems, root), check)


def read_marks(path, problems, root=None):
    def check(d):
        wrong = [k for k, good in (("at", _at), ("id", lambda v: re.fullmatch(ID, str(v)))) if k not in d or not good(d[k])]
        if "solved" in d:
            return wrong + ([] if type(d.get("void")) is bool else ["void"])
        return wrong + ([] if d.get("why") in ("not clear", "check", "slow page") else ["why"])
    return _lines(File(path, problems, root), check)


def read_open_exam(path, problems, root=None):
    f = File(path, problems, root)
    d = f.json()
    if d is None:
        return {}
    good = isinstance(d, dict) and isinstance(d.get("answers"), dict) and all(isinstance(a, dict) and "given" in a for a in d["answers"].values()) and isinstance(d.get("later", []), list) \
        and type(d.get("part")) is int and _at(d.get("at")) and isinstance(d.get("exam"), str)
    if not good:
        f.bad(1, 'looks like {"exam": "M01-exam1", "part": 1, "at": "2027-01-08T19:20:00", "answers": {"interest-m4": {"given": ["10%"], "seconds": 20}}, "later": []}.')
        return {}
    return d


def _place(v):
    """Where the student stopped: in the review, in the gym, or at a page of a class."""
    return v is None or isinstance(v, dict) and (v.get("review") is True or v.get("gym") is True or bool(re.fullmatch(CLASS, str(v.get("class")))) and type(v.get("page", 1)) is int)


def _pause(v):
    return isinstance(v, dict) and _at(v.get("at")) and isinstance(v.get("why"), str)


BLOCK = {"id": lambda v: isinstance(v, str) and bool(v), "planned": lambda v: type(v) is int and v in BLOCKS, "start": _at, "active": _number, "longest": _number,
         "pauses": lambda v: isinstance(v, list) and all(_pause(x) and _number(x.get("seconds")) and _number(x.get("after")) for x in v),
         "place": _place, "sessions": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)}
BLOCK_LINE = {**BLOCK, "end": _at, "extra": _number, "how": lambda v: v in ("done", "left")}
OPEN_BLOCK = {**BLOCK, "seen": _at, "run": _number, "paused": lambda v: v is None or _pause(v), "tab": lambda v: v is None or isinstance(v, str), "seq": lambda v: type(v) is int}


def read_blocks(path, problems, root=None):
    """The focus blocks that are over."""
    return _lines(File(path, problems, root), lambda d: [k for k, good in BLOCK_LINE.items() if k not in d or not good(d[k])])


def read_open_block(path, problems, root=None):
    f = File(path, problems, root)
    d = f.json()
    if d is None:
        return {}
    wrong = [k for k, good in OPEN_BLOCK.items() if k not in d or not good(d[k])] if isinstance(d, dict) else ["{ … }"]
    if wrong:
        f.bad(1, f"these values are missing or wrong: {', '.join(wrong)}.")
        return {}
    return d


def void_answers(marks):
    """Questions that were wrong: {question: time}. Their answers up to then do not count."""
    return {m["id"]: m["at"] for m in marks if m.get("void")}


# texts of the pages, in all languages

def read_texts(folder, problems):
    """assets/en.json, es.json, pt-BR.json: the same names and the same {places} in all of them."""
    out = {}
    for lang in LANGUAGES:
        f = File(Path(folder) / f"{lang}.json", problems, folder)
        d = f.json()
        out[lang] = d if isinstance(d, dict) else {}
        for k, v in out[lang].items():
            base = out["en"].get(k)
            if base is None:
                f.bad(f.key_line(k), f"`{k}` is not in en.json.")
            elif not v:
                f.bad(f.key_line(k), f"`{k}` is empty.")
            elif places(base) != places(v):
                f.bad(f.key_line(k), f"`{k}` has not the same {{places}} as en.json: {sorted(places(base) ^ places(v))}.")
        for k in out["en"]:
            if k not in out[lang]:
                f.bad(1, f"`{k}` is missing.")
    return out


def places(v):
    return set(re.findall(r"\{(\w+)\}", json.dumps(v, ensure_ascii=False)))


# the whole course

PARTS = ("raw", "course", "journey", "knowledge", "questions", "exams", "progress")


class Course:
    """Everything in one course folder. `problems` has what is wrong."""

    def __init__(self, folder):
        self.folder, self.problems = Path(folder), []
        p, r = self.problems, self.folder
        some = lambda path, read, empty: read(r / path, p, r) if (r / path).exists() else empty
        self.course = some("course.json", read_course, {})
        if not self.course and not (r / "course.json").exists():
            p.append(Problem("course.json", 0, "is missing."))
        self.profile = read_profile(r / "profile.json", p, r)
        self.raw = {}
        for path in sorted((r / "2-raw-content").glob("S*.md")):
            one = read_raw(path, p, r)
            for where, page in one["pages"].items():
                if where in self.raw:
                    p.append(Problem(path.relative_to(r).as_posix(), page["line"], f"`{where}` is also in {self.raw[where]['path']}."))
                self.raw[where] = {**page, "path": path.name, "language": one.get("language")}
        self.report = some("2-raw-content/report.md", read_report, {})
        self.index = some("3-course/index.md", read_index, None)
        self.journey = some("3-course/journey.md", read_journey, None)
        self.classes = {}
        for path in sorted((r / "3-course").glob("M*/C*.md")):
            one = read_class(path, p, r)
            one["path"] = path.relative_to(r).as_posix()
            self.classes[f"{path.parent.name[:3]}-{path.name[:3]}"] = one
        self.kts = some("4-knowledge/kt.txt", read_kts, {})
        self.compare = some("4-knowledge/compare.txt", read_compare, [])
        self.questions = {}
        for path in sorted((r / "5-questions").glob("M*.txt")):
            for q in read_questions(path, p, r):
                q["path"] = path.relative_to(r).as_posix()
                self.questions[q["id"]] = q
        self.exams = some("5-questions/exams.txt", read_exams, [])
        self.guide = some("5-questions/guide.txt", read_guide, None)
        self.history = some("progress/history.jsonl", read_history, [])
        self.marks = some("progress/marks.jsonl", read_marks, [])
        self.open_exam = some("progress/open-exam.json", read_open_exam, {})
        self.blocks = some("progress/blocks.jsonl", read_blocks, [])
        self.open_block = some("progress/open-block.json", read_open_block, {})
        for m in self.index["modules"] + self.index["not_included"] if self.index else ():
            m["empty"] = bool(m["from"])
            m["from"] = list(dict.fromkeys(p for w in m["from"] for p in self._real(w)))
            m["empty"] = m["empty"] and not m["from"]                       # only pages that were skipped: nobody has to know
        self._pages()
        self._names()

    def classes_in_order(self):
        return [c for m in self.index["modules"] for c in m["classes"]] if self.index else []

    def _real(self, where):
        """The pages behind an address in the syllabus: S02 can be a whole file, and a range can go over a page that was skipped."""
        if where in self.raw:
            return [where]
        return [x for x in self.raw if x.startswith(where + "-")] or ([] if where in self.report else [where])

    def _pages(self):
        """The report explains every page, and the raw content has every page that the report says it has."""
        bad = lambda path, line, text: self.problems.append(Problem(path, line, text))
        path = "2-raw-content/report.md"
        if not self.report:
            if self.raw:
                bad(path, 0, "is missing. Run `extract`.")
            return
        lines = {}
        for where in self.report:
            lines.setdefault(where.split("-")[0], []).append(where)
        for where, x in self.report.items():
            if where not in self.raw and any(fact in ("text ✔", "picture ✔", "photo ✔", "picture: later") for fact in x["facts"]):
                bad(path, x["line"], f"`{where}` is not in the raw content. Run `extract`.")
            count = next((int(m[1]) for m in (re.fullmatch(r"(\d+) (page|slide|sheet|part)s?", fact) for fact in x["facts"]) if m), None)
            if count is not None and count != len(lines[where]) - 1:
                bad(path, x["line"], f"{where} has {count} pages, but the report explains {len(lines[where]) - 1}. Run `extract`.")
        for where, x in self.raw.items():
            if where not in self.report:
                bad(f"2-raw-content/{x['path']}", x["line"], f"`{where}` is not in report.md. Run `extract`.")

    def _names(self):
        """Every name that one file uses must exist in the other file."""
        bad = lambda path, line, text: self.problems.append(Problem(path, line, text))
        kts = {k for k, x in self.kts.items() if not x["retired"]}
        known = lambda words, path, line, what: [
            bad(path, line, f"`{w}` is not in {what}.{near(w, words[1])}") for w in words[0] if words[1] and w not in words[1]]
        if self.index and self.course.get("language") and self.index.get("language") not in (None, self.course["language"]):
            bad("3-course/index.md", 3, f"the language is {self.index['language']}, but course.json says {self.course['language']}.")
        order = [c["id"] for c in self.classes_in_order()]
        modules = [m["id"] for m in self.index["modules"]] if self.index else []
        if self.index:
            for m in self.index["modules"] + self.index["not_included"]:
                known((m["from"], self.raw), "3-course/index.md", m["line"], "the raw content")
        if self.journey and order:
            for k, n in self.journey["at"].items():
                known(([k], order + modules), "3-course/journey.md", n, "the syllabus")
            seen = [k for k in self.journey["lines"] if k in order]
            if seen != [k for k in order if k in seen]:
                bad("3-course/journey.md", 1, "the classes are not in the order of the syllabus.")
        for cid, c in self.classes.items():
            if order and cid not in order:
                bad(c["path"], 1, f"{cid} is not in the syllabus.")
            topics = [t for ch in c["chapters"] for t in ch["topics"]]
            for d in [t["diagram"] for t in topics if "diagram" in t] + ([c["overview"]] if c["overview"] else []):
                if wrong := draw.problem(d, self.course.get("language")):
                    bad(c["path"], d["line"], wrong)
            for t in topics:
                at = t.get("at", {})
                if "formula" in t and (wrong := formula.problem(t["formula"])):
                    bad(c["path"], at["formula"], wrong)
                known((t.get("kt", []), kts), c["path"], at.get("kt", t["line"]), "kt.txt")
                known((t.get("uses", []), kts), c["path"], at.get("uses", t["line"]), "kt.txt")
                known((t.get("from", []), self.raw), c["path"], at.get("from", t["line"]), "the raw content")
                asked = {q.rsplit("-", 1)[0] for q in self.questions}               # the questions of a module are written after its pages
                known(([q for q in t.get("exercise", []) if q.rsplit("-", 1)[0] in asked], self.questions), c["path"], at.get("exercise", t["line"]), "the questions")
        for x in self.compare:
            known((x["kts"], kts), "4-knowledge/compare.txt", x["line"], "kt.txt")
            known((x["from"], self.raw), "4-knowledge/compare.txt", x["line"], "the raw content")
        for q in self.questions.values():
            known(([k for k in q["kts"] if k], kts), q["path"], q["line"], "kt.txt")
            known((q["from"], self.raw), q["path"], q["line"], "the raw content")
            for entry in (q, *q["wrong"]):
                if (d := entry.get("visual")) and (wrong := draw.problem(d, self.course.get("language"))):
                    bad(q["path"], d["line"], wrong)
            for w in q["wrong"]:
                known(([w["kt"]] if w["kt"] != "self" else [], kts), q["path"], w["line"], "kt.txt")
        if self.guide:
            known((self.guide["from"], self.raw), "5-questions/guide.txt", 1, "the raw content")
            for p in self.guide["parts"]:
                known(([w for w in p["names"] if not w.startswith("M")], kts), "5-questions/guide.txt", p["line"], "kt.txt")
                known(([w for w in p["names"] if w.startswith("M")], order + modules), "5-questions/guide.txt", p["line"], "the syllabus")
                p["kts"] = [k for k in self.kts if k in kts and any(w == k or w.startswith("M") and (self.kts[k]["home"] or "").startswith(w) for w in p["names"])]
        for x in self.exams:
            for part in x["parts"]:
                known((part["questions"], self.questions), "5-questions/exams.txt", part["line"], "the questions")

