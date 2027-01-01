"""The one command of the skill from-zero-to-hero.

  setup [files or folders]      what is missing on this computer for these file types
  new "Name" --goal exam        makes a course folder (--exam-date, --minutes, --language, --files, --in)
  extract                       reads new and changed files, and makes images of the pages that you must see
                                (--files adds files, --look "S01-p1 to S01-p40" chooses pages, --big shows them larger)
  outline                       every page in one line, and how large the course can be until the exam (--from S01-p300)
  show syllabus | journey | progress
                                the message for the student, ready for the chat (--language: the one the student writes in)
  status                        the courses here: what is done, what is next, the mastery
  check [part]                  tests the files: raw, course, journey, knowledge, questions, exams, progress. It also makes
                                the map of the ideas again: 4-knowledge/graph.md, coverage.md, map.json
  build                         makes the pages of all modules that are complete: 6-site
  serve                         opens the course in the browser (`Start studying` does the same). It runs until it is stopped: --no-browser, --port
  exam M01 | final | mock       makes an exam, or says which new questions it needs. A second time: the retake of what was wrong
                                (--anyway: also with questions that the student knows, or before all classes are read)
  changes                       pages of the files that changed, and where the course uses them (--done S01-p12 S01-p13, or --done all)
  marks                         what the student marked, with source and answers (--solve ID --text "what you did", --void: the question was wrong)
  blind M01                     the questions of a module without the solutions. --answers <file> compares the answers with the solutions

Every command works in the folder that is open. --course <folder> chooses one of several courses.
"""
import argparse
import sys
from datetime import date
from pathlib import Path

VERSION = "1.3.2"


def say(*lines):
    for line in lines:
        print(line)


def newest_format(folder):
    from parts.changes import convert
    try:
        say(*convert(folder))
    except ValueError as e:
        sys.exit(str(e))
    return folder


def one_course(args):
    from parts.courses import find
    found = find(args.course or ".")
    if len(found) == 1:
        return newest_format(found[0])
    if not found:
        sys.exit("There is no course here. Open its folder, or make one with `new`.")
    sys.exit("There are several courses here. Choose one with --course: " + ", ".join(str(f) for f in found))


HOW = "https://github.com/Vitalrenan/from-zero-to-hero#python-packages"


def setup(args):
    from parts.setup import look, types_in
    lost = [p for p in args.paths if not Path(p).exists()]
    if lost:
        sys.exit(f"Not found: {lost[0]}")
    lines, missing, unread = look(types_in(args.paths))
    say(*lines)
    if missing:
        say("", f"Missing Python packages: {' '.join(missing)}. Do not install them. The student does it, or saves the files as .txt, which need none.",
            f"How: {HOW}", f"They belong to this Python: {sys.executable}")
    if unread:
        say("", f"Without Office or LibreOffice these files are not read completely: {' '.join(sorted(set(unread)))}.",
            "Ask the student to save them as PDF, or to install LibreOffice (free).")
    return 1 if missing or unread else 0


def coming(day, today):
    """The next time this day of the year comes. 29 February can need some years."""
    for year in range(today.year, today.year + 9):
        try:
            if day.replace(year=year) >= today:
                return day.replace(year=year)
        except ValueError:
            pass


def new(args):
    from parts.courses import make
    from parts.files import day
    exam, today = day(args.exam_date), date.today()
    if args.exam_date and not exam:
        sys.exit(f"--exam-date must look like 2027-03-14. Now it is {args.exam_date}.")
    if exam and exam < today:
        sys.exit(f"Nothing was made: {exam} is over, today is {today}. Is it {coming(exam, today)}?")
    try:
        folder, copied, skipped = make(args.name, args.where, args.goal, args.exam_date, args.minutes, args.language, args.files)
    except FileExistsError as e:
        sys.exit(f"This folder exists already, so nothing was changed: {e}")
    except FileNotFoundError as e:
        sys.exit(f"Not found, so nothing was made: {e}")
    say(f"Made: {folder}", f"  {len(copied)} files copied to 1-sources. The files of the student did not change.")
    say(*(f"  not copied: {f.name} (this type is not read)" for f in skipped))


def extract(args):
    from parts.courses import add
    from parts.extract import run
    folder = one_course(args)
    try:
        copied, skipped = add(folder, args.files)
    except FileNotFoundError as e:
        sys.exit(f"Not found, so nothing was changed: {e}")
    say(*(f"Added: {f.name}" for f in copied), *(f"Not added: {f.name} (this type is not read)" for f in skipped))
    lines, code = run(folder, args.look, args.big)
    say(*lines)
    return code


def status(args):
    from parts.courses import find, status as about
    found = find(args.course or ".")
    if not found:
        say("No course in this folder.", 'Start with "First conversation" in SKILL.md.')
    for f in found:
        say(*about(newest_format(f)))


def outline(args):
    from parts.files import Course
    from parts.show import outline as lines, room
    c = Course(one_course(args))
    if not c.raw:
        sys.exit("There is no raw content yet. Start with `extract`.")
    if args.start and args.start not in c.raw:
        sys.exit(f"`{args.start}` is not a page of the raw content. It looks like S01-p120.")
    say(*lines(c, args.start), "", room(c))


def show(args):
    from parts import show as texts
    from parts.files import Course
    from parts.limits import of
    c = Course(one_course(args))
    if not c.index:
        sys.exit("There is no syllabus yet. Write 3-course/index.md.")
    if args.what == "journey" and not c.course.get("approved"):
        sys.exit("The student has not said yes to the syllabus. First `show syllabus`, then wait.")
    if args.what == "journey" and not c.journey:
        sys.exit("There is no journey yet. Write 3-course/journey.md.")
    if args.what == "progress":
        from parts.study import Study
        if not c.kts:
            sys.exit("There are no KTs yet, so there is nothing to master.")
        say(*texts.progress(Study(c.folder), args.language))
        return 0
    parts = ("course.json", "3-course/index.md", *(("profile.json", "3-course/journey.md") if args.what == "journey" else ()))
    if wrong := [p for p in of(c, "course") if p.file in parts]:
        say(*(f"{p.file}:{p.line}  {p.text}" for p in wrong), "Correct this first. Then show it to the student.")
        return 1
    say(*getattr(texts, args.what)(c, args.language))                       # nothing else: Claude sends everything that stands here


def check(args):
    from parts.files import PARTS, Course, near
    from parts.graph import write
    from parts.limits import of
    from parts.quality import look, look_pages
    if args.part and args.part not in PARTS:
        sys.exit(f"`{args.part}` is not a part. Known: {', '.join(PARTS)}.{near(args.part, PARTS)}")
    c = Course(one_course(args))
    if made := write(c):
        say(f"Made again in 4-knowledge: {', '.join(made)}")
    found = of(c, args.part)
    say(*(f"{p.file}:{p.line}  {p.text}" for p in found[:60]))
    if len(found) > 60:
        say(f"… and {len(found) - 60} more")
    say(f"{len(found)} problem{'s' if len(found) > 1 else ''}" if found else "No problem found.")
    if args.part == "questions":
        say(*look(c))
    if args.part == "course":
        say(*look_pages(c))
    return 1 if found else 0


def blind(args):
    from parts.blind import compare, sheet
    from parts.files import Course
    c = Course(one_course(args))
    some = [q for q in c.questions.values() if q["path"] == f"5-questions/{args.module}.txt"]
    if not some:
        sys.exit(f"There are no questions in 5-questions/{args.module}.txt.")
    if not args.answers:
        say(*sheet(c, some))
        return 0
    if not Path(args.answers).is_file():
        sys.exit(f"Not found: {args.answers}")
    lines, same, n = compare(some, Path(args.answers).read_text("utf-8", errors="replace"), {w: f"{x['title']} {x['text']}" for w, x in c.raw.items()})
    say(*lines, f"{same} of {n} answers are the same ({same / n:.0%}).")
    return 1 if lines else 0


def build(args):
    from parts.files import Course
    from parts.limits import of
    from parts.site import build as make, complete
    c = Course(one_course(args))
    if wrong := [p for p in of(c) if not p.file.startswith("progress/")]:
        say(*(f"{p.file}:{p.line}  {p.text}" for p in wrong[:30]), f"{len(wrong)} problems. Correct them first: `check`.")
        return 1
    if args.module and args.module not in {m["id"] for m in complete(c)}:
        sys.exit(f"{args.module} is not complete: it needs the pages of all its classes and 5-questions/{args.module}.txt.")
    say(*make(c))


def serve(args):
    from parts import server, site
    from parts.files import Course
    folder = one_course(args)
    c = Course(folder)
    if not c.index or not site.complete(c):
        sys.exit("There is nothing to study yet: no module has all its pages and questions.")
    if site.stale(c):
        try:
            site.build(c)
        except Exception as e:                                              # Claude is writing just now: the pages from before are good enough
            if not (Path(folder) / "6-site" / "course.js").exists():
                raise
            say(f"The pages were not made again ({e}). You see the ones from before.")
    running, address = server.start(folder, args.port or c.course.get("port") or 8770)
    if not args.no_browser:
        server.show(address)
    if not running:
        say(f"The course is open already: {address}")
        return 0
    say(f"{c.course['name']}: {address}", "Leave this window open while you study. Close it when you are done.")
    sys.stdout.flush()
    try:
        running.serve_forever()
    except KeyboardInterrupt:
        pass


def exam(args):
    from parts import exam as e
    from parts.study import Study
    s, k = Study(one_course(args)), args.key
    if not s.c.index or k not in e.keys(s):
        sys.exit(f"`{k}` is not an exam of this course. " + ("A mock exam needs 5-questions/guide.txt: references/exams.md." if k == "mock" else f"Known: {', '.join(e.keys(s))}.") if s.c.index else "There is no syllabus yet.")
    if wrong := [p for p in s.c.problems if p.file.startswith("5-questions/")]:
        say(*(f"{p.file}:{p.line}  {p.text}" for p in wrong[:20]), "Correct this first.")
        return 1
    kind, x = e.next_kind(s, k)
    if x:
        now = e.about(s, k, s.done())["next"]
        say(f"{x['id']} is there already. The student is at part {now['part']} of {len(x['parts'])}: {now['questions']} questions.")
        return 0
    if kind == "retake":
        about = e.about(s, k, s.done()).get("retake")
        if not about:
            say("Everything was right in the last one. Nothing to repeat.")
            return 0
        if not about["open"]:
            say(f"The retake with {about['n']} KTs is possible from {about['from']} on. A new day shows if it stays in the memory.")
            return 0
    if not e.ready(s, k) and not args.anyway:
        left = [y["id"] for m in s.c.index["modules"] if k in ("final", "mock", m["id"]) for y in m["classes"] if y["id"] not in s.done()]
        say(f"The student has not read these classes: {', '.join(left)}. Say it, and ask if they want the exam now. Then use --anyway.")
        return 1
    some, need = e.gather(s, k, kind)
    if not some:
        sys.exit("There are no questions for it yet. Write 5-questions first.")
    if need and not args.anyway:
        say(f"{len(set(need))} KTs have no new question. Write these first (references/exams.md), then run this again:", *(f"  {w}" for w in e.wanted(s, k, need, kind)))
        return 1
    x = e.make(s, k, kind)
    size = [len(p["questions"]) for p in x["parts"]]
    say(f"Made: {x['id']}, {sum(size)} questions in {len(size)} part{'s' if len(size) > 1 else ''} ({' + '.join(map(str, size))}). It is on the page `Exams` of the course: `serve`.")
    if k == "mock" and sum(size) < s.c.guide["questions"]:
        say(f"The real exam has {s.c.guide['questions']}. For more questions the course needs more of them.")


def marks(args):
    from parts import changes
    from parts.study import Study
    s = Study(one_course(args))
    if not args.solve:
        say(*changes.marks(s) or ["Nothing is marked."])
        return 0
    if not args.text.strip():
        sys.exit('Say what you did: --text "the unit is there now"')
    try:
        n = changes.solve(s, args.solve, args.text, args.void)
    except ValueError as e:
        sys.exit(str(e))
    say(f"Solved: {args.solve}." + (f" {n} answer{'s' if n != 1 else ''} to it do not count any more." if args.void else ""))


def changes(args):
    from parts import changes as ch
    folder = one_course(args)
    now = ch.waiting(folder)
    if args.done:
        some = [x.strip(",") for x in args.done]
        if wrong := [x for x in some if x not in now and x != "all"]:
            sys.exit(f"Not in the list: {', '.join(wrong)}. Known: {', '.join(now) or 'none'}, or all.")
        ch.remember(folder, {} if "all" in some else {w: k for w, k in now.items() if w not in some})
    say(*ch.listing(folder) or ["No changed page waits."])


def main():
    for stream in (sys.stdout, sys.stderr):                                 # a Windows console may not know ✔ or ã
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="mastery.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="command", metavar="command")
    where = argparse.ArgumentParser(add_help=False)
    where.add_argument("--course")
    p = sub.add_parser("setup")
    p.add_argument("paths", nargs="*")
    p = sub.add_parser("new")
    p.add_argument("name")
    p.add_argument("--goal", choices=("exam", "school", "work", "curiosity"), required=True)
    p.add_argument("--exam-date")
    p.add_argument("--minutes", type=int, choices=(10, 20, 30), default=20)
    p.add_argument("--language", choices=("en", "es", "pt-BR"))
    p.add_argument("--files", nargs="*", default=[])
    p.add_argument("--in", dest="where", default=".")
    p = sub.add_parser("extract", parents=[where])
    p.add_argument("--files", nargs="*", default=[])
    p.add_argument("--look", default="")
    p.add_argument("--big", action="store_true")
    p = sub.add_parser("outline", parents=[where])
    p.add_argument("--from", dest="start")
    p = sub.add_parser("show", parents=[where])
    p.add_argument("what", choices=("syllabus", "journey", "progress"))
    p.add_argument("--language", choices=("en", "es", "pt-BR"))
    sub.add_parser("status", parents=[where])
    p = sub.add_parser("check", parents=[where])
    p.add_argument("part", nargs="?")
    p = sub.add_parser("blind", parents=[where])
    p.add_argument("module")
    p.add_argument("--answers")
    p = sub.add_parser("build", parents=[where])
    p.add_argument("module", nargs="?")
    p = sub.add_parser("serve", parents=[where])
    p.add_argument("folder", nargs="?")
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--port", type=int)
    p = sub.add_parser("exam", parents=[where])
    p.add_argument("key")
    p.add_argument("--anyway", action="store_true")
    p = sub.add_parser("marks", parents=[where])
    p.add_argument("--solve", metavar="ID")
    p.add_argument("--text", default="")
    p.add_argument("--void", action="store_true")
    p = sub.add_parser("changes", parents=[where])
    p.add_argument("--done", nargs="+", metavar="PAGE")
    args, extra = ap.parse_known_args()
    if len(extra) == 1 and "course" in args and not args.course and (Path(extra[0]) / "course.json").exists():
        args.course, extra = extra[0], []                                   # `outline my-course`
    if extra:
        ap.error("not known: " + " ".join(extra))
    if not args.command:
        ap.print_help()
        return 0
    if getattr(args, "folder", None):                                        # `serve my-course`, and the start file
        args.course = args.course or args.folder
    return globals()[args.command](args) or 0


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        sys.exit("from-zero-to-hero needs Python 3.10 or newer. This is " + sys.version.split()[0] + ".")
    sys.exit(main())
