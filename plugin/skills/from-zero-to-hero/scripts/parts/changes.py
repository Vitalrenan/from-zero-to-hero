"""A course that is in use changes: marked questions, new and changed files, older formats. Nothing here touches the answers of the student.

  progress/marks.jsonl            what the student marked, and what Claude did about it: one new line for each, nothing is deleted
  2-raw-content/changes.md        pages of the files that changed after the syllabus was written, until Claude has looked at them
"""
import json
import re
import shutil
from pathlib import Path

from .files import FORMAT, SOURCE, Course, pages, split

FILE = "2-raw-content/changes.md"
TOP = "# Pages that changed in the files of the student. `changes` shows where the course uses them, `changes --done` takes them away."
KINDS = ("changed", "gone")
OLD = 90_000                                                                # S01-p90012 = page 12 of the old file, when another page has the number 12 now
STEPS = {}                                                                  # {1: function(folder)}: makes format 2 out of format 1. There is only one format so far


class _Quiet:
    def bad(self, n, text):
        pass


# marks

def marks(study):
    """What waits for Claude: every open mark, where it stands, and what the student answered."""
    c, out = study.c, []
    for id_, m in study.marked().items():
        q = c.questions.get(id_)
        out.append(f"{id_} | {m['why']} | {m['at'][:10]}" + (f" | the student says: {json.dumps(m['note'], ensure_ascii=False)}" if m.get("note") else ""))
        if q:
            given = ["right" if e["right"] else "wrong" + (f" (chose {e['picked']})" if e.get("picked") not in (None, "self") else "")
                     for e in c.history if e["type"] == "answer" and e["question"] == id_ and e["place"] != "again"]
            out += [f"  {q['path']}:{q['line']}", f"  source: {', '.join(q['from'])}", f"  answers: {', '.join(given[-6:]) or 'none yet'}"]
        elif id_ in c.kts:
            for path, t in topics(c):
                if id_ in t.get("kt", []):
                    out += [f"  {path}:{t['line']}  {t['title']}", f"  source: {', '.join(t.get('from', []))}"]
        else:
            out.append("  is not in the course any more")
    return out


def solve(study, id_, text, void=False):
    """Closes a mark. void = the question was wrong, so its old answers do not count."""
    with study.lock:
        study.load()
        if void and id_ not in study.c.questions:
            raise ValueError(f"`{id_}` is not a question, so it has no answers to take away. Leave out --void.")
        if id_ not in study.marked() and not void:                          # a wrong question that Claude found alone has no mark
            raise ValueError(f"`{id_}` has no open mark. Known: {', '.join(study.marked()) or 'none'}.")
        study._add("marks.jsonl", {"at": study._at(), "id": id_, "solved": text.strip(), "void": void})
        return sum(e["type"] == "answer" and e["question"] == id_ for e in study.c.history)


# changed files

def topics(c):
    return [(x["path"], t) for x in c.classes.values() for ch in x["chapters"] for t in ch["topics"]]


def waiting(folder):
    """{page: changed | gone}"""
    path = Path(folder) / FILE
    rows = [split(x[2:]) for x in path.read_text("utf-8-sig", "replace").splitlines() if x.startswith("- ")] if path.exists() else []
    return {r[0]: r[1] for r in rows if len(r) == 2 and r[1] in KINDS}


def remember(folder, now):
    from .extract import write
    path = Path(folder) / FILE
    if now:
        write(path, "\n".join([TOP, *(f"- {w} | {k}" for w, k in now.items())]) + "\n")
    else:
        path.unlink(missing_ok=True)


def where_used(c, page):
    """Every line of the course that says something from this page."""
    hit = lambda some: any(x == page or page.startswith(x + "-") for x in some)
    out = [f"{path}:{t['line']}  page \"{t['title']}\"" for path, t in topics(c) if hit([*t.get("from", []), *([t["picture"]] if t.get("picture") else [])])]
    out += [f"4-knowledge/compare.txt:{x['line']}  {' and '.join(x['kts'])}" for x in c.compare if hit(x["from"])]
    out += [f"{q['path']}:{q['line']}  question {q['id']}" for q in c.questions.values() if hit([*q["from"], *([q["picture"]] if q.get("picture") else [])])]
    return out + (["5-questions/guide.txt:1  the exam guide"] if c.guide and hit(c.guide["from"]) else [])


def listing(folder):
    """The pages that wait, with the lines of the course that must be compared with them."""
    c, out = Course(folder), []
    for w, kind in waiting(folder).items():
        used, n = where_used(c, w), re.search(r"-p9\d{4}$", w)
        out += [f"{w} | {kind}" + (f" (page {int(n[0][3:])} of the old file)" if n else "") + ("" if used else " | not used in the course")] + [f"  {x}" for x in used]
    return out


def _old(where):
    return re.sub(r"\d+$", lambda m: str(int(m[0]) + OLD), where)


def after_extract(folder, before, moved, fresh):
    """`before` = addresses that were there, `moved` = {old: new}, `fresh` = addresses with new content. Only for a course with a syllabus."""
    if not (Path(folder) / "3-course/index.md").exists():
        return []
    new = set(Course(folder).raw)
    changed = [w for w in fresh if w in before and w not in moved]
    gone = [w for w in before if w not in moved and (w not in new or w in moved.values())]
    lost = {w: _old(w) if w in new else w for w in gone}                    # the number belongs to another page now: nothing may point to that one
    moved = moved | {w: x for w, x in lost.items() if w != x}
    gone = [lost[w] for w in gone if where_used(Course(folder), w)]         # nobody misses a page that no text uses
    old = waiting(folder)
    now = {moved.get(w, w): k for w, k in old.items() if moved.get(w, w) in new or k == "gone"}
    now |= {w: "changed" for w in changed} | {w: "gone" for w in gone}
    out = []
    if moved and (files := renumber(folder, moved, new)):
        out.append(f"The pages have new numbers, and these files name the new ones now: {', '.join(files)}")
    if now != old:
        remember(folder, now)
    if now:
        out.append(f"The course uses the old text of these pages: `changes` shows where. {len(now)} page{'s' if len(now) > 1 else ''}, see references/changes.md")
    return out


ADDRESS = re.compile(rf"{SOURCE}-p\d+(?: to (?:{SOURCE}-)?p\d+)?(?!\w)")


def renumber(folder, moved, new):
    """A page came in or went out, so slide 12 is slide 13 now: all files of the course name the new number. Texts stay as they are."""
    from .extract import ranges, write
    folder, done = Path(folder), []

    def one(m):
        some = pages(_Quiet(), 0, m[0])
        if not any(w in moved for w in some):
            return m[0]
        if len(some) == 1:
            return moved[some[0]]
        return ranges(w for w in (moved.get(x, x) for x in some) if w in new) or m[0]

    rules = [("3-course/index.md", r"(?<=\| )S\d.*$"), ("3-course/M*/C*.md", r"(?<=^from: )S\d.*$|(?<=^picture: )S\d.*$"), ("4-knowledge/compare.txt", r"S\d.*$"),
             ("5-questions/M*.txt", r"(?<=\| )S\d.*$|(?<=^picture: )S\d.*$"), ("5-questions/guide.txt", r"(?<=\| )S\d.*$")]
    for pattern, part in rules:
        for path in sorted(folder.glob(pattern)):
            lines = path.read_text("utf-8").split("\n")
            after = [re.sub(part, lambda m: ADDRESS.sub(one, m[0]), x) if _names_pages(pattern, x) else x for x in lines]
            if after != lines:
                write(path, "\n".join(after))
                done.append(path.relative_to(folder).as_posix())
    return done


def _names_pages(pattern, line):
    """Only the lines that hold addresses. A question or an explanation never changes."""
    if pattern.endswith("index.md"):
        return line.startswith(("# M", "- "))
    if pattern.endswith("C*.md"):
        return line.startswith(("from: ", "picture: "))
    if pattern.endswith("compare.txt"):
        return not line.startswith(("same:", "differs:", "remember:"))
    return line.startswith(("id: ", "picture: ", "# Exam guide"))


# a newer version of the skill

def convert(folder):
    """An older course gets the format of this version. First a copy, and `progress` is never touched. Returns lines for Claude."""
    folder = Path(folder)
    path = folder / "course.json"
    try:
        have = json.loads(path.read_text("utf-8-sig")).get("format")
    except (OSError, ValueError, AttributeError):
        return []                                                           # `check` explains it
    if type(have) is not int or have == FORMAT:
        return []
    if have > FORMAT:
        raise ValueError(f"{folder.name} was made with a newer version of the skill (format {have}, this one knows {FORMAT}). Update the skill first. Nothing was changed.")
    if any(n not in STEPS for n in range(have, FORMAT)):
        return []
    parts = [p for p in folder.iterdir() if p.name not in ("1-sources", "6-site", "progress") and not p.name.startswith(".")]
    copy = folder / f".before-format-{FORMAT}"
    if copy.exists():                                                       # stopped in the middle the last time: start again from the copy
        _back(copy, folder)
    else:
        half = folder / f".before-format-{FORMAT}.part"
        shutil.rmtree(half, ignore_errors=True)
        half.mkdir()
        for p in parts:
            shutil.copytree(p, half / p.name) if p.is_dir() else shutil.copy2(p, half / p.name)
        half.rename(copy)
    try:
        for n in range(have, FORMAT):
            STEPS[n](folder)
        d = json.loads(path.read_text("utf-8-sig")) | {"format": FORMAT}
        path.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")
    except Exception:
        _back(copy, folder)
        raise
    return [f"{folder.name} has the format of this version now. The files from before are in {copy.name}, the progress did not change."]


def _back(copy, folder):
    for p in copy.iterdir():
        to = folder / p.name
        if p.is_dir():
            shutil.rmtree(to, ignore_errors=True)
            shutil.copytree(p, to)
        else:
            shutil.copy2(p, to)
