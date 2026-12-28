"""The deeper checks of a course: sizes, pages that nobody explains, language, and nothing before the student said yes.

files.py checks the form of every single file. Here is what only shows when you see the files together.
"""
import re

from . import graph, quality
from .extract import NAMES, SURE, language, ranges
from .files import Problem, answers, near

TITLE, GOAL, LINE = 60, 120, 80                                             # letters: it must fit on a phone
PAGE, WORLD, MORE = 45, 20, 80                                              # words
SCENES = 3                                                                  # one page in 3 has an example from the world of the student
CLASSES = 60                                                                # in one course
VAGUE = {   # nobody can test these
    "en": "understand know learn study see get have be discover explore".split(),
    "es": "entender comprender conocer saber aprender estudiar ver tener descubrir explorar".split(),
    "pt-BR": "entender compreender conhecer saber aprender estudar ver ter descobrir explorar".split()}
ACTIONS = {"en": "choose, compare, explain, calculate, name", "es": "elegir, comparar, explicar, calcular, nombrar",
           "pt-BR": "escolher, comparar, explicar, calcular, dizer"}


def count(text):
    """Words as a person counts them: `1,331` is one word, `=` is none."""
    return sum(bool(re.search(r"\w", x)) for x in text.split())


def problems(c):
    """All problems of a course: the form, and what this file finds."""
    found = list(c.problems)
    to = lambda name: lambda line, text: found.append(Problem(name, line, text))
    if c.index:
        _syllabus(c, to("3-course/index.md"))
    if c.index and c.journey:
        _journey(c, to("3-course/journey.md"))
    for cid, x in c.classes.items():
        _class(c, cid, x, to(x["path"]))
    found += graph.problems(c) + quality.problems(c)
    early = [name for name, there in (("3-course/journey.md", c.journey), ("class files", c.classes), ("4-knowledge/kt.txt", c.kts), ("5-questions", c.questions)) if there]
    if early and not c.index:
        to("3-course/index.md")(0, f"is missing, but there is already: {', '.join(early)}.")
    elif early and not c.course.get("approved"):
        to("course.json")(1, f"`approved` is empty: the student has not said yes to the syllabus. But there is already: {', '.join(early)}. `show syllabus`, then wait.")
    return found


def of(c, part=None):
    """The problems of one part, in the order of the files."""
    where = {"raw": ("2-raw-content/",), "course": ("course.json", "profile.json", "3-course/"), "journey": ("3-course/journey.md",),
             "knowledge": ("4-knowledge/",), "questions": ("5-questions/M",), "exams": ("5-questions/exams.txt", "5-questions/guide.txt"), "progress": ("progress/",)}
    return sorted((p for p in problems(c) if part is None or p.file.startswith(where[part])), key=lambda p: (p.file, p.line))


def _language(c, line, text, bad):
    want, found = c.course.get("language"), language(text)
    if want and found not in ("?", want) and count(text) >= SURE:
        bad(line, f"is in {NAMES[found]}, but the course is in {NAMES.get(want, want)}.")


def _long(line, text, most, what, bad):
    if len(text) > most:
        bad(line, f"{what} has {len(text)} letters. {most} is the limit.")


def _syllabus(c, bad):
    x, lang = c.index, c.course.get("language")
    modules, goals, out = x["modules"], x["goals"], x["not_included"]
    if goals and not 2 <= len(goals) <= 7:
        bad(goals[0]["line"], f"{len(goals)} goal{'s' if len(goals) > 1 else ''}. Write 2 to 7: what the student can do at the end.")
    for g in goals:
        first = re.match(r"\W*([^\W\d_]+)", g["text"])
        if first and first[1].lower() in VAGUE.get(lang, ()):
            bad(g["line"], f"nobody can test `{first[1]}`. Start with something that the student does: {ACTIONS[lang]} …")
        _long(g["line"], g["text"], GOAL, "the goal", bad)
    if (n := sum(len(m["classes"]) for m in modules)) > CLASSES:
        bad(modules[0]["line"], f"{n} classes. {CLASSES} is the limit of one course: make several courses, or leave something out.")
    if x.get("course") and x["course"] != c.course.get("name", x["course"]):
        bad(1, f"the course is `{x['course']}` here and `{c.course['name']}` in course.json. Write one name in both, with its accents and capital letters.")
    titles = {}
    for m in modules:
        n = len(m["classes"])
        if len(modules) > 1 and n == 1:
            bad(m["line"], f"{m['id']} has only 1 class. Join it with another module.")
        if n > 7 and not m["parts"]:
            bad(m["line"], f"{m['id']} has {n} classes. 7 is the limit: make two modules, or submodules `## {m['id']}-A Title`.")
        for p in m["parts"]:
            k = sum(y["part"] == p["id"] for y in m["classes"])
            if not 1 <= k <= 7:
                bad(m["line"], f"the submodule {p['id']} has {k} classes. It needs 1 to 7.")
        for y in m["classes"]:
            if m["parts"] and not y["part"]:
                bad(y["line"], f"{y['id']} is in no submodule. {m['id']} has submodules, so every class needs one.")
            if y["minutes"] and not 5 <= y["minutes"] <= 20:
                bad(y["line"], f"{y['id']} takes {y['minutes']} minutes. " + ("Make two classes: 20 is the limit." if y["minutes"] > 20 else "Join it with another class: 5 is the least."))
        for y in [m, *m["classes"]]:
            _long(y["line"], y["title"], TITLE, "the title", bad)
            same = titles.setdefault(y["title"].casefold(), y["id"])
            if same != y["id"] and not (y is m["classes"][0] and same == m["id"] and n == 1):
                bad(y["line"], f"{y['id']} has the same title as {same}.")
    used = {w for m in modules for w in m["from"]}
    left = {w for y in out for w in y["from"]}
    for y in out:
        if both := [w for w in y["from"] if w in used]:
            bad(y["line"], f"{ranges(both)} is not included, but a module uses it, too.")
    if missing := [w for w in c.raw if w not in used and w not in left]:
        bad(modules[0]["line"] if modules else 1, f"{ranges(missing)}: in no module. Every page of the student needs a place: "
            f"a module (after `|`), or `# Not included` with the reason: `- why | {missing[0]}`.")
    _language(c, 1, " . ".join([x.get("for", ""), x.get("before", ""), *(g["text"] for g in goals + out), *(y["title"] for m in modules for y in [m, *m["classes"]])]), bad)


def _journey(c, bad):
    j, at = c.journey, c.journey["at"]
    where = lambda k: j["where"].get(k, 1)
    p = c.profile
    names = [*answers(p), *p.get("before", [])]
    theme = p.get("theme")
    if j["theme"] and j["theme"] != (theme or j["theme"]):
        bad(where("theme"), f"the theme is `{j['theme']}`, but profile.json says `{theme}`.")
    elif not theme and j["theme"] not in (None, "neutral", *names):
        bad(where("theme"), f"`{j['theme']}` is no answer in profile.json.{near(j['theme'], names)} Without answers the theme is `neutral`.")
    for k in (j["names"] or {}).values():
        _long(where("theme"), k, 24, f"`{k}`", bad)
    if j["names"] and len(set(map(str.casefold, j["names"].values()))) < 3:
        bad(where("theme"), "module, class and exam need three different names.")
    _long(where("goal"), j["goal"], GOAL, "the goal", bad)
    if len(j["icons"]) > 8:
        bad(where("icons"), f"{len(j['icons'])} icons. 8 is the limit.")
    titles = {y["id"]: y["title"] for m in c.index["modules"] for y in [m, *m["classes"]]}
    if missing := [k for k in titles if k not in j["lines"]]:
        bad(max(at.values(), default=1), f"{', '.join(missing[:8])}{' …' if len(missing) > 8 else ''}: no line. Every module and every class needs one.")
    seen = {}
    for k, text in j["lines"].items():
        _long(at[k], text, LINE, "the line", bad)
        same = seen.setdefault(text.casefold(), k)
        if same != k:
            bad(at[k], f"{k} has the same line as {same}.")
        if text.casefold() == titles.get(k, "").casefold():
            bad(at[k], f"{k} is only the title again. Say why it matters in the world of the student.")
    _language(c, 1, " . ".join([j["goal"], *j["lines"].values()]), bad)


def _class(c, cid, x, bad):
    module = next((m for m in (c.index or {}).get("modules", []) if m["id"] == cid[:3]), None)
    plan = next((y for y in module["classes"] if y["id"] == cid), None) if module else None
    if plan and x["class"] and x["class"] != plan["title"]:
        bad(1, f"the title is `{x['class']}`, but the syllabus says `{plan['title']}`.")
    if plan and x["minutes"] and x["minutes"] != plan["minutes"]:
        bad(1, f"it has {x['minutes']} minutes, but the syllabus says {plan['minutes']}.")
    topics = [t for ch in x["chapters"] for t in ch["topics"]]
    if len(x["chapters"]) > 4:
        bad(x["chapters"][4]["line"], f"{len(x['chapters'])} chapters. 4 is the limit.")
    if len(topics) > 12:
        bad(topics[12]["line"], f"{len(topics)} pages. 12 is the limit: make two classes, and tell the student.")
    for ch in x["chapters"]:
        if len(ch["topics"]) > 6:
            bad(ch["line"], f"the chapter `{ch['title']}` has {len(ch['topics'])} pages. 6 is the limit.")
        if ch["topics"] and not ch["done"]:
            bad(ch["line"], f"the chapter `{ch['title']}` has no line `done:` at its end: what the student can do now.")
    if topics and not x["overview"]:
        bad(topics[-1]["line"], "the class has no line `overview:` at its end: one diagram with everything.")
    if "interests" not in c.profile:                                        # courses from before 1.1 had one on almost every page
        own = [n for n, t in enumerate(topics) if "world" in t]
        if len(own) > (most := -(-len(topics) // SCENES)):
            bad(topics[own[most]]["at"]["world"], f"{len(own)} of {len(topics)} pages have `world:`. {most} at most, one page in {SCENES}: keep only the ones that really explain the idea.")
        elif close := next((b for a, b in zip(own, own[1:]) if b == a + 1), None):
            bad(topics[close]["at"]["world"], "two pages with `world:` stand side by side. Keep the better one.")
    titles = {}
    for t in topics:
        at, name = t.get("at", {}), f"the page `{t['title']}`"
        _long(t["line"], t["title"], TITLE, name, bad)
        if titles.setdefault(t["title"].casefold(), t) is not t:
            bad(t["line"], f"{name} appears twice.")
        n = count(t.get("idea", "")) + sum(map(count, t["bullets"]))
        if n > PAGE:
            bad(t["line"], f"{name} has {n} words. {PAGE} is the limit: shorten it, or make two pages.")
        if len(t["bullets"]) > 5:
            bad(t["line"], f"{name} has {len(t['bullets'])} bullets. 5 is the limit.")
        show = [k for k in ("diagram", "picture", "formula", "code") if k in t]
        if names := t.get("diagram", {}).get("kind") == "picture":          # the names of the numbers in a picture
            show.remove("diagram")
        if not show:
            bad(at["diagram"] if names else t["line"], f"{name} has only the names of a picture. Say which picture: `picture: S01-p12`." if names else
                f"{name} has nothing to look at. Give it `diagram:`, `picture:`, `formula:` or `code:`.")
        elif len(show) > 1:
            bad(at[show[1]], f"{name} has {' and '.join(f'`{k}:`' for k in show)}. One thing to look at is enough: keep the best one, or make two pages.")
        for k, text, most in (("world", t.get("world", {}).get("text", ""), WORLD), ("differs", t.get("differs", ""), WORLD), ("more", t.get("more", ""), MORE)):
            if count(text) > most:
                bad(at.get(k, t["line"]), f"`{k}:` has {count(text)} words. {most} is the limit.")
        if module and (other := [w for w in t.get("from", []) if w not in module["from"]]):
            bad(at.get("from", t["line"]), f"{ranges(other)} is not in {module['id']} of the syllabus. Add it there, or use another page.")
    _language(c, 1, " . ".join([x["class"], x["goal"], *(" ".join([t["title"], t.get("idea", ""), *t["bullets"], t.get("more", "")]) for t in topics)]), bad)
