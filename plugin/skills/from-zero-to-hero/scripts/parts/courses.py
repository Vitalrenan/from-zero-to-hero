"""Makes a course folder, finds the courses, and says what is done and what comes next."""
import json
import os
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

from . import changes, engine, quality, show
from .files import FORMAT, MINUTES, Course, plain, read_course, void_answers
from .limits import problems
from .setup import TYPES

FOLDERS = ("1-sources", "2-raw-content", "3-course", "4-knowledge", "5-questions", "6-site", "progress")


def folder_name(name):
    """'Independência do Brasil' -> 'independencia-do-brasil'"""
    return re.sub(r"[^a-z0-9]+", "-", plain(name)).strip("-")[:60].strip("-") or "course"


def find(start):
    """The course folder itself, or the courses one or two levels below."""
    start = Path(start)
    if (start / "course.json").exists():
        return [start]
    found = [p.parent for g in ("*/course.json", "*/*/course.json") for p in sorted(start.glob(g))]
    return [f for f in found if not any(x.startswith(".") for x in f.relative_to(start).parts)]


def make(name, where, goal, exam_date=None, minutes=20, language=None, files=()):
    """A new course folder. Returns (folder, copied files, files that were not copied)."""
    where = Path(where)
    folder = where / folder_name(name)
    if folder.exists():
        raise FileExistsError(folder)
    found = _all(files)
    ports = [read_course(c / "course.json", []).get("port", 0) for c in find(where)]
    for sub in FOLDERS:
        (folder / sub).mkdir(parents=True)
    course = {"format": FORMAT, "name": name, "language": language, "goal": goal, "exam_date": exam_date,
              "minutes_a_day": minutes, "port": max([8769, *ports]) + 1, "approved": None}
    (folder / "course.json").write_text(json.dumps(course, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")
    start_file(folder)
    return folder, *add(folder, found)


def _all(files):
    """Every file in these files and folders."""
    found = [f for p in map(Path, files) for f in (sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p])]
    lost = [f for f in found if not f.exists()]
    if lost:
        raise FileNotFoundError(lost[0])
    return found


def add(folder, files):
    """Copies files to 1-sources. Returns (copies, files that were not copied)."""
    copied, skipped = [], []
    for f in _all(files):
        if f.suffix.lower() not in TYPES or f.name.startswith((".", "~$")):
            skipped.append(f)
            continue
        to, n = Path(folder) / "1-sources" / f.name, 2
        while to.exists():
            to, n = to.with_name(f"{f.stem} ({n}){f.suffix}"), n + 1
        to.parent.mkdir(exist_ok=True)
        shutil.copy2(f, to)
        copied.append(to)
    return copied, skipped


# A plugin has a new folder for every version, and the old one is deleted some days later. So the start file looks for the newest version itself
IN_PLUGIN = "skills/from-zero-to-hero/scripts/mastery.py"
NEWEST = ("import re,runpy,sys;from pathlib import Path;"
          f"f=max(Path(sys.argv[1]).glob('*/{IN_PLUGIN}'),key=lambda p:[int(n) for n in re.findall('[0-9]+',p.parts[-5])],default=None)"
          " or sys.exit('The plugin From Zero to Hero is not on this computer any more. Install it again, then open this file.');"
          "sys.argv=[str(f)]+sys.argv[2:];sys.path[0]=str(f.parent);runpy.run_path(str(f),run_name='__main__')")


def start_file(folder, script=None):
    """The file that the student opens with a double-click."""
    script = str(script or Path(__file__).resolve().parents[1] / "mastery.py")
    plugin = re.fullmatch(r"(.+[\\/]plugins[\\/]cache[\\/][^\\/]+[\\/][^\\/]+)[\\/][^\\/]+[\\/]skills[\\/]from-zero-to-hero[\\/]scripts[\\/]mastery\.py", script)
    code, script = (f'-c "{NEWEST}" ', plugin[1]) if plugin else ("", script)
    home, python = str(Path.home()), sys.executable
    if os.name == "nt":
        short = lambda p: p.replace(home, "%USERPROFILE%") if p.lower().startswith(home.lower()) else p
        text = ("@echo off\r\nchcp 65001 >nul\r\ntitle From Zero to Hero\r\n"
                f'"{short(python)}" -X utf8 {code}"{short(script)}" serve "%~dp0."\r\nif errorlevel 1 pause\r\n')
        path = folder / "Start studying.bat"
    else:
        short = lambda p: p.replace(home, "$HOME") if p.startswith(home) else p
        text = f'#!/bin/sh\ncd "$(dirname "$0")" && exec "{short(python)}" {code}"{short(script)}" serve .\n'
        path = folder / ("Start studying.command" if sys.platform == "darwin" else "Start studying.sh")
    path.write_bytes(text.encode("utf-8"))
    if os.name != "nt":
        path.chmod(0o755)
    return path


def moved_skill(folder):
    """The skill has another place now, so `Start studying` must know it. Returns a line for Claude."""
    for name in ("Start studying.bat", "Start studying.command", "Start studying.sh"):
        path = Path(folder) / name
        try:
            text = path.read_bytes().decode("utf-8", "replace") if path.exists() else ""
        except OSError:
            continue
        m = re.search(r'"([^"]+)" serve', text)
        place = m and Path(m[1].replace("%USERPROFILE%", str(Path.home())).replace("$HOME", str(Path.home())))
        if place and not (place.is_file() if place.suffix == ".py" else any(place.glob(f"*/{IN_PLUGIN}"))):
            start_file(folder)
            return "  start  the skill has a new place, so the start file was made again"


def next_step(c):
    """(what is done, the next step). The numbers are the steps in SKILL.md, "Making a course"."""
    done, folder = [], c.folder
    root = folder / "1-sources"
    sources = [f.relative_to(root).as_posix() for f in sorted(root.rglob("*")) if f.is_file() and f.suffix.lower() in TYPES and not f.name.startswith((".", "~$"))]
    if sources:
        done.append(f"{len(sources)} source files")
    if not sources and not c.raw:
        return done, "step 1: put the files of the student in 1-sources"
    read = {top["file"] for w, top in c.report.items() if top["file"]}
    later = [x["facts"] for x in c.report.values() if "picture: later" in x["facts"]]
    blind = [x for x in later if "text ✔" not in x]                         # photos and scans: without your eyes there is no text
    if c.raw:
        done.append(f"raw content ({len(c.raw)} pages" + (f", {len(later)} with pictures that you have not seen)" if later else ")"))
    left = [f for f in sources if f not in read]
    if left or not c.raw and not read:
        return done, f"step 1: `extract` (not read yet: {', '.join(left[:5]) or 'everything'}{' …' if len(left) > 5 else ''})"
    if (folder / "2-raw-content" / "new.md").exists():
        return done, "step 2: `extract`, so your notes in new.md go into the raw files"
    if not c.index and (blind or 0 < len(later) <= 40):
        return done, "step 2: `extract` names the images that you must see"
    if not c.course.get("language") and c.raw:
        return done, 'step 2: the language of the course is not clear. Ask the student, then write it in course.json: "language"'
    if not c.index:
        return done, "step 3: write the syllabus 3-course/index.md" + (". Then look at the pictures module by module" if later else "")
    modules, classes = c.index["modules"], c.classes_in_order()
    done.append(f"syllabus ({len(modules)} modules, {len(classes)} classes)")
    if not c.course.get("approved"):
        return done, 'step 3: `check course`, `show syllabus`, then stop until the student says yes. After the yes, write the day in course.json: "approved"'
    if not c.journey:
        return done, "step 4: write the journey 3-course/journey.md, `check course`, then `show journey`"
    done.append("journey")
    if not c.kts:
        return done, "step 5: write the KTs 4-knowledge/kt.txt"
    done.append(f"{sum(not k['retired'] for k in c.kts.values())} KTs")
    ready, at = [], {k["home"] for k in c.kts.values()} - {None}
    for m in modules:
        if at and not any(x["id"] in at for x in m["classes"]):             # a large course: the KTs of one module after the other
            return done + ready, f"step 5: write the KTs of {m['id']} ({m['title']})"
        for x in m["classes"]:
            if x["id"] not in c.classes:
                return done + ready, f"step 6: write the pages of {x['id']} ({x['title']})"
        if not (folder / "5-questions" / f"{m['id']}.txt").exists():
            n = sum(not k["retired"] and (k["home"] or "").startswith(m["id"]) for k in c.kts.values())
            return done + ready, f"step 7: write the questions of {m['id']} ({m['title']}): {n} KTs with {quality.told(quality.amount(quality.size(c))[0])} each"
        if not any((folder / "6-site").glob(f"{m['id']}*")):
            return done + ready, f"step 8: `check`, `build` {m['id']} ({m['title']})"
        ready.append(f"{m['id']} ready to study")
    return done + ready, None


FEELS = {"easy": "too easy", "good": "good", "hard": "too hard"}


def _feeling(folder):
    """What the student said after a class."""
    try:
        d = json.loads((folder / "progress/settings.json").read_text("utf-8"))["feeling"]
        return {k: v for k, v in d.items() if v in FEELS}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def status(folder, now=None):
    """Some short lines about one course, for Claude."""
    c, now = Course(folder), now or datetime.now()
    found = problems(c)
    d, today = c.course, engine.study_day(now.isoformat())
    exam = date.fromisoformat(d["exam_date"]).toordinal() if d.get("exam_date") else None
    about = [d.get("name", "?"), d.get("language") or "language not known yet", d.get("goal", "?")]
    if exam:
        about.append(f"exam on {d['exam_date']}, " + (f"in {exam - today} days" if exam >= today else "already over"))
    about.append(f"{d.get('minutes_a_day', '?')} minutes a day")
    out = [f"{Path(folder).name} | " + " | ".join(about)]
    done, after = next_step(c)
    out.append(f"  done   {', '.join(done) or 'nothing yet'}")
    out.append(f"  next   {after or 'the course is ready. See What the student asks in SKILL.md'}")
    if not c.journey and not (Path(folder) / "profile.json").exists():
        out.append("  ask    career, hobbies and places: form 2 in references/first-conversation.md, then write profile.json")
    asks = [f"{show.pages(c, [w])}: {x[5:] if x.startswith('ask: ') else x}" for w, r in c.report.items() for x in r["facts"] if x.startswith(("ask: ", "not readable: "))]
    out += [f"  ask    {x}" for x in asks[:3]] + ([f"  ask    {len(asks) - 3} more in 2-raw-content/report.md"] if len(asks) > 3 else [])
    if c.history:
        kts = engine.replay(c.history, void_answers(c.marks), now=now.astimezone())
        m = engine.mastery(kts, [k for k, x in c.kts.items() if not x["retired"]], today, exam)
        asks = sum(len(levels) for _, levels in engine.review(kts, today, MINUTES.get(d.get("minutes_a_day"), 30), exam))
        out.append(f"  study  {m['mastered']} of {m['of']} KTs mastered, average {m['average']:.0%}, planned for the review of today: {asks} questions")
    if line := moved_skill(folder):
        out.append(line)
    open_marks = {}
    for m in c.marks:
        open_marks.pop(m["id"], None) if "solved" in m else open_marks.setdefault(m["id"], m)
    if open_marks:
        out.append(f"  marks  {len(open_marks)} from the student or the engine: `marks`, then references/changes.md")
    if some := changes.waiting(folder):
        out.append(f"  files  {len(some)} pages changed in the files: `changes`, then references/changes.md")
    feeling = _feeling(c.folder)
    if feeling:
        out.append("  feels  " + ", ".join(f"{k}: {FEELS[v]}" for k, v in feeling.items()) + ". Fit the classes that are not written yet")
    if c.index and c.index["modules"] and not c.history:
        out.append("  time   " + ". ".join(show.time(c, show.Words("en"), now.date())))
    if found:
        out.append(f"  check  {len(found)} problem{'s' if len(found) > 1 else ''} in the files: run `check`")
    return out
