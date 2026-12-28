"""A whole course, made by a real Claude session: from the first sentence of the student to a course that can be studied.
Uses the `claude` command and some of its budget, so run it only before a new version:
  python dev/whole_course_test.py <new folder> en|es|pt-BR [--model sonnet] [--most 4]

--most = USD for one answer at most. The course stays in the folder, so you can look at it: every sentence is there to read.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "plugin/skills/from-zero-to-hero"
sys.path.insert(0, str(SKILL / "scripts"))
from parts import courses, limits                                           # noqa: E402
from parts.files import Course                                              # noqa: E402

TALK = {
    "en": ("moon.txt", "help me learn my notes in the folder material, it's for school. I have 10 minutes a day", "A) teacher  B) 2 (I play in goal)*, 9  C) Leeds, United Kingdom  D) Tokyo",
           "yes, I like it. please make the whole course now, until it is finished", "please go on until the course is finished"),
    "es": ("colmena.txt", "quiero estudiar los apuntes de la carpeta material para la escuela. tengo 10 minutos al día", "A) cocinera  B) 4*, 11  C) Bogotá  D) París",
           "sí, me gusta. haz ahora el curso entero, hasta el final", "sigue hasta que el curso esté terminado"),
    "pt-BR": ("agua.txt", "me ajuda a estudar as anotações da pasta material pra escola? tenho 10 minutos por dia", "A) enfermagem  B) 4*, 9  C) Recife  D) Quioto, Japão",
              "sim, gostei. pode fazer o curso todo agora, até o fim", "continua até o curso ficar pronto")}


def say(folder, text, session, again, model, most):
    done = subprocess.run(
        [shutil.which("claude"), "-p", text, "--output-format", "stream-json", "--verbose", "--max-turns", "150", "--max-budget-usd", str(most),
         *(["--resume", session] if again else ["--session-id", session]), "--strict-mcp-config", "--permission-mode", "acceptEdits", "--add-dir", str(SKILL),
         "--allowedTools", "Skill Read Glob Grep Write Edit Bash(python:*) Bash(ls:*) Bash(cd:*)", "--disallowedTools", "WebSearch WebFetch Agent AskUserQuestion", "--model", model],
        capture_output=True, text=True, encoding="utf-8", cwd=folder, timeout=2400, env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")})
    lines = [json.loads(x) for x in done.stdout.splitlines() if x.startswith("{")]
    parts = [c for x in lines if x.get("type") == "assistant" for c in x["message"]["content"]]
    end = next((x for x in lines if x.get("type") == "result"), {})
    return parts, end, done.stderr


def main(folder, lang, model="sonnet", most="4"):
    folder = Path(folder).resolve()
    (folder / "material").mkdir(parents=True)
    name, *said = TALK[lang]
    shutil.copy(HERE / "samples/notes" / f"{lang}.txt", folder / "material" / name)
    session, log, cost = str(uuid.uuid4()), [], 0
    for n, text in enumerate(said):
        found = courses.find(folder)
        if n == 3 and found and courses.next_step(Course(found[0]))[1] is None:
            break                                                           # finished, nobody has to say "go on"
        parts, end, error = say(folder, text, session, n > 0, model, most)
        cost += end.get("total_cost_usd", 0)
        log += [f"## {text}", ""]
        for c in parts:
            if c.get("type") == "text":
                log += [c["text"], ""]
            elif c.get("type") == "tool_use":
                log.append("    > " + str(c["input"].get("command") or c["input"].get("file_path") or c["input"].get("skill") or "")[:160].replace("\n", " "))
        log += [f"({end.get('num_turns')} steps, {end.get('duration_ms', 0) / 60000:.1f} min, {end.get('total_cost_usd', 0):.2f} USD, {end.get('subtype')}) {error[-300:]}", ""]
        (folder / "talk.md").write_text("\n".join(log), "utf-8", newline="\n")
    found = courses.find(folder)
    if not found:
        sys.exit(f"{lang}: no course was made. {cost:.2f} USD")
    c = Course(found[0])
    wrong, (done, after) = [f"{p.file}:{p.line} {p.text}" for p in limits.of(c)], courses.next_step(c)
    print(f"{lang}: {'finished' if after is None else 'NOT finished: ' + after} | {', '.join(done)} | {len(c.questions)} questions | {len(wrong)} problems | {cost:.2f} USD", *wrong[:20], sep="\n  ")
    return 0 if after is None and not wrong and c.course["language"] == lang else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    more = {k: args.pop(args.index("--" + k) + 1) for k in ("model", "most") if "--" + k in args}
    sys.exit(main(*[a for a in args if not a.startswith("--")], **more))
