"""Makes the pages of a course: 6-site. Everything here comes from the files of the course, nothing from `progress`, so it can always be made again.

  index.html, journey.html, review.html, gym.html, block.html, exams.html, M01-C01.html …   one shell each: the scripts draw the page
  course.js      name, theme, modules, classes, KTs, maps, pages that compare, texts in the language of the course
  pages/         images of the pages of the student's files, for the button "Original page" and for pictures
"""
import hashlib
import json
import re
import shutil
from html import escape
from pathlib import Path

from . import draw, formula, graph, show, study
from .files import ASSETS, LANGUAGES, icons, read_texts

SCRIPTS = ("common", "scene", "quiz", "focus", "journey", "lesson", "review", "gym", "exam", "dashboard", "start")
PAGES = ("index", "journey", "review", "gym", "block", "exams")
EMPTY = '<path stroke="none" d="M0 0h24v24H0z" fill="none" />'                # every icon has this invisible square
DEFAULT = {"exam": "target-arrow", "school": "school", "work": "briefcase", "curiosity": "bulb"}      # icons for a course without a theme
OTHERS = ("book-2", "pencil", "brain", "star", "puzzle", "flag-3")
WIDTH = 1200
FONTS = {"text": ("Recursive", "400 800"), "label": ("Recursive Mono", "500 800")}            # file: name in style.css, and its weights
SHELL = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script>try {{ document.documentElement.dataset.theme = localStorage.getItem("mastery theme") || "light"; }} catch {{ /* not allowed: light */ }}</script>
<link rel="stylesheet" href="site.css?{stamp}">
</head>
<body>
<div class="site" lang="{lang}" data-page="{page}"></div>
<noscript>{noscript}</noscript>
<script src="site.js?{stamp}"></script>
<script src="course.js?{stamp}"></script>
<script>{data}Start.go();</script>
</body>
</html>
"""


def js(value):
    """JSON inside a script: nothing in it can end the script."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "\\u003c/").replace("<!--", "\\u003c!--").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def complete(c):
    """Modules with all pages and questions."""
    return [m for m in c.index["modules"] if m["classes"] and (c.folder / "5-questions" / f"{m['id']}.txt").exists()
            and all(x["id"] in c.classes for x in m["classes"])] if c.index else []


def originals(c, made):
    """{page: {"file": name, "img": path or None, "lines": text or None}} for every source page that a class or a question shows."""
    from .extract import Raw, _what
    raw, out, folder = Raw(c.folder), {}, made / "pages"
    folder.mkdir(parents=True, exist_ok=True)
    want = {w for x in c.classes.values() for ch in x["chapters"] for t in ch["topics"] for w in [*t.get("from", []), *([t["picture"]] if t.get("picture") else [])]}
    want |= {q["picture"] for q in c.questions.values() if q.get("picture")}
    docs = {}
    for w in sorted(want):
        page = c.raw.get(w)
        if not page:
            continue
        path, img = folder / f"{w}.jpg", None
        try:
            what = _what(raw, w)
            source = what and Path(what[1] if what[0] == "pdf" else what[1][0])
            if source and (not path.exists() or path.stat().st_mtime < source.stat().st_mtime):
                _image(docs, what, path)
            img = f"pages/{w}.jpg" if what else None
        except Exception:                                                   # a damaged file, or a package is missing: the text is there
            img = None
        lines = [x.strip().removeprefix("- ") for x in page["text"].split("\n") if x.strip() and not x.startswith((">", "|--", "|:-"))]
        out[w] = {"file": show.pages(c, [w]), "title": page["title"], **({"img": img} if img else {"lines": lines[:60]})}
    for d in docs.values():
        d.close()
    for old in folder.glob("*.jpg"):
        if old.stem not in out:
            old.unlink()
    return out


def _image(docs, what, path):
    from . import pictures
    if what[0] == "pdf":
        im = pictures._page(docs, what[1], what[2], WIDTH, 1700)
    else:
        im = pictures._file(what[1][0], WIDTH, 1700)
    part = path.with_name(path.name + ".part")
    im.save(part, "JPEG", quality=84)
    part.replace(path)


def figure(t, lang, source):
    """The one thing to look at on a page."""
    img = ""
    if t.get("picture"):
        page = source.get(t["picture"], {})
        img = f'<img class="photo" src="{escape(page["img"])}" alt="{escape(page.get("title") or t["title"])}">' if page.get("img") else ""
    d = t.get("diagram")
    if d and d["kind"] == "picture":
        return draw.diagram(d, lang, svg=img)
    return (draw.diagram(d, lang) if d else "") + img + (formula.draw(t["formula"]) if t.get("formula") else "") + (draw.code(t["code"]) if t.get("code") else "")


def lesson(c, cid, source):
    """All screens of a class in their order."""
    x, lang = c.classes[cid], c.course["language"]
    module = next(m for m in c.index["modules"] if any(y["id"] == cid for y in m["classes"]))
    steps, n = [{"kind": "start"}], 0
    for i, ch in enumerate(x["chapters"]):
        learned = []
        for t in ch["topics"]:
            n += 1
            learned += t.get("kt", [])
            d = t.get("diagram")
            steps.append({
                "kind": "page", "n": n, "chapter": ch["title"], "title": t["title"], "idea": draw.rich(t["idea"]), "bullets": [draw.rich(b) for b in t["bullets"]],
                "figure": figure(t, lang, source), "wide": bool(d and draw.broad(d) or t.get("code")), "world": t.get("world"), "differs": t.get("differs"),
                "more": draw.rich(t["more"]) if t.get("more") else None, "kt": (t.get("kt") or t.get("uses") or [None])[0],
                "sources": [source[w] for w in t["from"] if w in source]})
            steps += [{"kind": "exercise", "q": study.public(c.questions[q])} for q in t.get("exercise", ()) if q in c.questions]
        if i + 1 < len(x["chapters"]):
            steps.append({"kind": "chapter", "chapter": ch["title"], "done": ch["done"], "kts": learned})
    steps.append({"kind": "finish", "done": x["chapters"][-1]["done"], "overview": draw.diagram(x["overview"], lang) if x["overview"] else "",
                  "kts": [k for ch in x["chapters"] for t in ch["topics"] for k in t.get("kt", [])], "last": module["classes"][-1]["id"] == cid})
    return {"id": cid, "goal": x["goal"], "steps": steps}


def static(c):
    """What the pages know without the progress of the student."""
    lang, j = c.course["language"], c.journey or {}
    kts, ready = graph.active(c), {m["id"] for m in complete(c)}
    names = {k: x["name"] for k, x in kts.items()}
    where = {}
    for cid, x in c.classes.items():
        for n, t in enumerate((t for ch in x["chapters"] for t in ch["topics"]), 1):
            for k in t.get("kt", []):
                where[k] = [cid, n]
    modules = []
    for m in c.index["modules"]:
        ids = [k for k in kts if (kts[k]["home"] or "").startswith(m["id"])]
        modules.append({"id": m["id"], "title": m["title"], "line": j.get("lines", {}).get(m["id"], ""), "ready": m["id"] in ready,
                        "map": draw.graph(ids, {k: kts[k]["needs"] for k in ids}, names) if ids else "",
                        "classes": [{"id": y["id"], "title": y["title"], "minutes": y["minutes"] or 12, "line": j.get("lines", {}).get(y["id"], ""),
                                     "ready": m["id"] in ready, "kts": [k for k in ids if kts[k]["home"] == y["id"]]} for y in m["classes"]]})
    mine = j.get("icons") or [DEFAULT.get(c.course.get("goal"), "book"), *OTHERS]
    problems = []
    text = read_texts(ASSETS, problems)[lang]
    return {"lang": lang, "name": c.course["name"], "goal": j.get("goal") or (c.index["goals"][0]["text"] if c.index.get("goals") else ""), "icons": mine,
            "theme": {"names": j.get("names"), "icon": mine[0]}, "kts": {k: {"name": names[k], "needs": [n for n in x["needs"] if n in kts], "page": where.get(k)} for k, x in kts.items()},
            "modules": modules, "compare": [{"kts": x["kts"], "same": x["same"], "differs": x["differs"], "remember": x["remember"]} for x in c.compare],
            "goals": sorted(study.MINUTES.values())}, {k: v for k, v in text.items() if not k.startswith(("study_", "syllabus", "graph_", "approve"))}


def newest(c):
    """The time of the last change in the files of the course."""
    look = [c.folder / "course.json", c.folder / "profile.json", *(p for d in ("3-course", "4-knowledge", "5-questions") for p in (c.folder / d).rglob("*") if p.name not in ("coverage.md", "exams.txt"))]
    return max((p.stat().st_mtime for p in look if p.is_file()), default=0)


def maker():
    """A short name for this version of the skill. Not the time of its files: a new version can have files that are older than the course."""
    h = hashlib.sha256()
    for p in sorted([*ASSETS.glob("*.*"), *Path(__file__).parent.glob("*.py")]):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()[:10]


def stale(c):
    path, by = c.folder / "6-site" / "course.js", c.folder / "6-site" / "made-by.txt"
    return not path.exists() or not by.exists() or by.read_text("utf-8").strip() != maker() or path.stat().st_mtime < newest(c)


def build(c):
    """Writes the pages of all complete modules. Returns lines for Claude."""
    to = c.folder / "6-site"
    to.mkdir(exist_ok=True)
    lang = c.course["language"]
    assert lang in LANGUAGES
    data, text = static(c)
    source = originals(c, to)
    by = maker()
    stamp = f"{int(newest(c)):x}{by}"
    script = "\n".join((ASSETS / f"{x}.js").read_text("utf-8").replace("'use strict';\n", "") for x in SCRIPTS)
    sprite = "".join(f'<symbol id="i-{k}" viewBox="0 0 24 24">{v.replace(EMPTY, "")}</symbol>' for k, v in icons().items() if f"'{k}'" in script or k in data["icons"])
    fonts = "".join(f'@font-face {{ font-family: "{name}"; font-weight: {weights}; font-display: swap; src: url("{file}.woff2") format("woff2"); }}\n' for file, (name, weights) in FONTS.items())
    _write(to / "site.css", fonts + (ASSETS / "style.css").read_text("utf-8"))
    _write(to / "site.js", "'use strict';\n" + script)
    for file in FONTS:
        shutil.copyfile(ASSETS / f"{file}.woff2", to / f"{file}.woff2")
    (to / "nunito.woff2").unlink(missing_ok=True)                           # the font before 1.2
    keep, made = {f"{p}.html" for p in PAGES}, []
    shell = lambda page, title, extra="": SHELL.format(lang=lang, title=escape(title), stamp=stamp, page=page, data=extra, noscript="JavaScript")
    for page in PAGES:
        _write(to / f"{page}.html", shell(page, c.course["name"]))
    for m in complete(c):
        for x in m["classes"]:
            name = f"{x['id']}.html"
            keep.add(name)
            _write(to / name, shell("class", f"{x['title']} · {c.course['name']}", f"App.lesson = {js(lesson(c, x['id'], source))};\n"))
        made.append(m["id"])
    for old in to.glob("*.html"):
        if old.name not in keep and re.fullmatch(r"M\d\d-C\d\d", old.stem):
            old.unlink()
    _write(to / "course.js", f"App.course = {js(data)};\nApp.text = {js({lang: text})};\nApp.sprite = {js(sprite)};\n")      # the last one: `stale` looks at its time
    _write(to / "made-by.txt", by + "\n")
    lost = [w for w, x in source.items() if not x.get("img")]
    pictures = sorted({t["picture"] for x in c.classes.values() for ch in x["chapters"] for t in ch["topics"] if t.get("picture")} | {q["picture"] for q in c.questions.values() if q.get("picture")})
    out = [f"Built: {', '.join(made) or 'no module is complete yet'}. {len([k for k in keep if k.startswith('M')])} classes, {len(source) - len(lost)} images of the files."]
    out += [f"No image of {w}, but a page or a question needs it. Look at 1-sources, then `extract --look {w}`." for w in pictures if w in lost]
    return out


def _write(path, text):
    """Only when something changed, and never half of it. course.js is always written, because of its time."""
    if path.name != "course.js" and path.exists() and path.read_text("utf-8") == text:
        return
    part = path.with_name(path.name + ".part")
    part.write_text(text, "utf-8", newline="\n")
    part.replace(path)
