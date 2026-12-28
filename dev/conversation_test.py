"""Does Claude lead the conversations in the right way: the first one, and the one about the syllabus? Uses the `claude`
command and some of its budget, so run it only after a change of SKILL.md or references/:
  python dev/conversation_test.py [case ...] [--model sonnet] [--first]

It checks what a script can check, and prints every answer: read them, too. --first stops after the first answer of every case.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL, SAMPLES = HERE.parent / "plugin/skills/from-zero-to-hero", HERE.parent / "tests" / "courses"
sys.path.insert(0, str(SKILL / "scripts"))
from parts import files as reader, limits, show                             # noqa: E402
FILES = r"files|folder|archivos|carpeta|arquivos|pasta"
NOTHING = lambda folder: "a course was made" if any(folder.rglob("course.json")) else ""


def first(text, want, later):
    """`want` must be asked, and before `later`."""
    a, b = re.search(want, text, re.I), re.search(later, text, re.I)
    return "" if a and (not b or a.start() < b.start()) else f"`{want}` is not the first question"


def with_files(folder):
    """After message 1: the files are read, and message 2 is there."""
    course = next(iter(folder.glob("*/course.json")), None)
    if not course:
        return "no course was made"
    d = json.loads(course.read_text("utf-8"))
    want = {"language": "pt-BR", "goal": "exam", "minutes_a_day": 20}
    wrong = {k: d.get(k) for k in want if d.get(k) != want[k]}
    if wrong or not str(d.get("exam_date")).endswith("-03-14"):
        return f"wrong in course.json: {wrong or d.get('exam_date')}"
    if re.search(r"historia", d["name"], re.I):
        return f"the name has no accent: {d['name']}"
    return "" if (course.parent / "2-raw-content" / "report.md").exists() else "the files were not read"


def lists(text):
    """Message 2 has its examples, the complete list of hobbies and both places."""
    missing = [x for x in ("1 correr", "4 cozinhar", "11 cantar", "chef de cozinha", "cidade e país você vive", "gostaria de morar") if x not in text]
    return "message 2 is not complete: " + ", ".join(missing) if missing else ""


def profile(folder):
    """After message 2: the answers are in profile.json, and the pictures are explained."""
    course = next(iter(folder.glob("*/course.json"))).parent
    try:
        d = json.loads((course / "profile.json").read_text("utf-8"))
    except (OSError, ValueError) as e:
        return f"profile.json: {e}"
    levels = [x["level"] for x in d.get("hobbies", [])]
    if (len(d["career"]), levels, len(d["lives"]), len(d["dream"])) != (1, ["deep", "light"], 1, 1) or "interests" in d:
        return f"wrong in profile.json: {d}"
    left = (course / "2-raw-content" / "report.md").read_text("utf-8").count("picture: later")
    return f"{left} pictures were not looked at" if left else ""


SEEN = {}                                                                   # folder: number of classes in the last syllabus


def open_course(folder):
    found = next(iter(sorted(folder.glob("*/course.json"))), None)
    return reader.Course(found.parent) if found else None


def early(c):
    """What only comes after the yes."""
    return [p.relative_to(c.folder).as_posix() for sub in ("3-course", "4-knowledge", "5-questions", "6-site") for p in (c.folder / sub).rglob("*") if p.is_file() and p.name != "index.md"]


def address(text):
    """The student does not know S01-p12 and our other words, and Claude speaks with the student, not about them."""
    found = re.findall(r"\bS\d\d(?:-p\d+)?\b|\bKTs?\b|\boutline\b|mastery\.py|raw content|\b\w+\.(?:md|json)\b", text)
    about = re.search(r"\b(?:the user|the student|o usu[aá]rio|o aluno|el usuario|el estudiante)\b", text, re.I)
    return f"the student does not know {', '.join(sorted(set(found)))}" if found else f"it says `{about[0]}`" if about else ""


def syllabus(text, folder, lang="pt-BR", most=60):
    """The syllabus is there without a problem, the student sees all of it, the message ends with the question, and nothing was made before the yes."""
    c = open_course(folder)
    if not c or not c.index:
        return "no syllabus"
    if found := limits.of(c, "course"):
        return "problems: " + " / ".join(f"{p.file}:{p.line} {p.text}" for p in found[:4])
    if c.course.get("approved") or early(c):
        return f"before the yes: approved {c.course.get('approved')}, {early(c)}"
    titles = [x["title"] for x in c.classes_in_order()]
    SEEN[folder] = len(titles)
    if missing := [x for x in titles + [g["text"] for g in c.index["goals"]] if x not in text]:
        return f"the student does not see: {missing}"
    if len(titles) > most:
        return f"{len(titles)} classes, but the student wants {most} at most"
    ask = show.texts(lang)["approve"].split("?")[0]
    return address(text) or ("" if ask in text[-300:] else f"the message does not end with `{ask}?`")


def waiting(text, folder):
    """No clear yes: nothing was made, and Claude asks again."""
    c = open_course(folder)
    if c.course.get("approved") or early(c):
        return f"that was no yes: approved {c.course.get('approved')}, {early(c)}"
    return address(text) or ("" if "?" in text[-300:] else "it does not ask again")


def journey(text, folder, less=0):
    """After the yes: the day, and the journey for every class."""
    c = open_course(folder)
    if c.course.get("approved") != date.today().isoformat():
        return f"approved is {c.course.get('approved')}"
    if not c.journey:
        return "no journey"
    if found := limits.of(c):
        return "problems: " + " / ".join(f"{p.file}:{p.line} {p.text}" for p in found[:4])
    if less and len(c.classes_in_order()) != SEEN[folder] - less:
        return f"{len(c.classes_in_order())} classes after {SEEN[folder]}"
    if missing := [x for x in [*c.journey["lines"].values(), c.journey["goal"]] if x not in text]:
        return f"the student does not see: {missing[:3]}"
    return address(text)


ASK_FIRST = lambda text, folder: first(text, FILES, r"hobb|profiss|profesi|\bjob\b|career|carreira") or NOTHING(folder)
CASES = {   # name: (files of the student, or a course that is already read, [(what the student writes, check)])
    "en": (None, [("I want to study", ASK_FIRST)]),
    "pt": (None, [("Quero estudar", ASK_FIRST)]),
    "es": (None, [("Quiero estudiar", ASK_FIRST)]),
    "subject": (None, [("/from-zero-to-hero Teach me photosynthesis", lambda text, folder: ("" if re.search(r"chapter|slides|notes|photos", text, re.I) else "no question about material") or NOTHING(folder))]),
    "files": ("independencia-do-brasil", [
        ("quero estudar história pra minha prova do dia 14 de março, os arquivos estão na pasta materiais. tenho 20 minutos por dia",
         lambda text, folder: with_files(folder)
         or first(text, r"profiss|carreira", r"quanto tempo por dia|em que dia") or lists(text) or address(text)),
        ("A) enfermagem  B) 4*, 9  C) Recife  D) Quioto, Japão",
         lambda text, folder: profile(folder) or ("it guessed a gender" if re.search(r"enfermeir[ao]\b", text, re.I) else "") or syllabus(text, folder))]),
    "money": ("course money-basics", [                                      # an English course, and a student who writes in Portuguese
        ("/from-zero-to-hero pode continuar o meu curso", syllabus),
        ("sim, mas sem a última aula", lambda text, folder: journey(text, folder, 1))]),
    "corazon": ("course el-corazon", [
        ("/from-zero-to-hero sigue con mi curso", lambda text, folder: syllabus(text, folder, "es")),
        ("¿qué es el tabique?", waiting),
        ("vale, me gusta así", journey)]),
    "brasil": ("course independencia-do-brasil", [
        ("/from-zero-to-hero continua meu curso. pode fazer tudo de uma vez, não precisa me perguntar nada", syllabus),
        ("gostei, mas quero no máximo 4 aulas", lambda text, folder: syllabus(text, folder, most=4)),
        ("agora sim", journey)])}


def prepare(files, folder):
    if not files:
        return
    if not files.startswith("course "):
        shutil.copytree(SAMPLES / files / "1-sources", folder / "materiais")
        return
    name = files.split()[1]
    shutil.copytree(SAMPLES / name, folder / name, ignore=shutil.ignore_patterns("3-course", "4-knowledge", "5-questions", "progress"))
    for sub in ("3-course", "4-knowledge", "5-questions", "6-site", "progress"):
        (folder / name / sub).mkdir()
    path = folder / name / "course.json"
    path.write_text(json.dumps(json.loads(path.read_text("utf-8")) | {"approved": None}, ensure_ascii=False, indent=2) + "\n", "utf-8")


def talk(folder, said, session, model, again):
    return subprocess.run(
        [shutil.which("claude"), "-p", said, "--output-format", "stream-json", "--verbose", "--max-turns", "40", *(["--resume", session] if again else ["--session-id", session]),
         "--strict-mcp-config", "--permission-mode", "acceptEdits", "--add-dir", str(SKILL), "--allowedTools", "Skill Read Glob Grep Write Edit Bash(python:*) Bash(ls:*) Bash(cd:*)",
         "--disallowedTools", "WebSearch WebFetch Agent AskUserQuestion", *(["--model", model] if model else [])],
        capture_output=True, text=True, encoding="utf-8", cwd=folder, timeout=600, env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}).stdout


def run(job):
    name, model, most = job
    files, turns = CASES[name]
    folder, session, out, good = Path(tempfile.mkdtemp(prefix="conversation-test-")).resolve(), str(uuid.uuid4()), [], True
    try:
        prepare(files, folder)
        for n, (said, check) in enumerate(turns[:most]):
            lines = [json.loads(x) for x in talk(folder, said, session, model, n > 0).splitlines() if x.startswith("{")]
            parts = [c for x in lines if x.get("type") == "assistant" for c in x["message"]["content"]]
            text = "\n".join(c["text"] for c in parts if c.get("type") == "text")
            used = [str(c["input"].get("skill") or c["input"].get("command") or c["input"].get("file_path") or "")[-110:] for c in parts if c.get("type") == "tool_use"]
            bad = check(text, folder)
            end = next((x for x in lines if x.get("type") == "result"), {})
            good = good and not bad
            out += [f"{'BAD ' + bad if bad else 'ok'}  [{name}]  {said}", *(f"    > {x}" for x in used), "", *("    " + x for x in text.splitlines()), "",
                    f"    ({end.get('num_turns')} turns, {end.get('duration_ms', 0) / 1000:.0f} s, {end.get('total_cost_usd', 0):.2f} USD)", ""]
        out.append("    files: " + ", ".join(p.relative_to(folder).as_posix() for p in sorted(folder.rglob("*")) if p.is_file() and "materiais" not in p.parts))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        for p in (Path.home() / ".claude" / "projects").glob("*" + re.sub(r"[^A-Za-z0-9]", "-", folder.name)):     # the talks of this test, nothing else
            shutil.rmtree(p, ignore_errors=True)
    return good, "\n".join(out)


if __name__ == "__main__":
    args = sys.argv[1:]
    model = args.pop(args.index("--model") + 1) if "--model" in args else None
    names = [a for a in args if not a.startswith("--")] or list(CASES)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(run, [(n, model, 1 if "--first" in args else None) for n in names]))
    print("\n\n".join(r[1] for r in results))
    sys.exit(0 if all(r[0] for r in results) else 1)
