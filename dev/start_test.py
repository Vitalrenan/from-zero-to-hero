"""Does Claude start the skill alone? Uses the `claude` command and some of its budget, so run it only after
a change of the description in SKILL.md:  python dev/start_test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NOTES = "Photosynthesis\n- Plants use light, water and carbon dioxide\n- They make glucose and oxygen\n- It happens in the chloroplasts\n"
ASK = [  # should it start?, what somebody writes
    (True, "quero estudar pra minha prova de biologia que é dia 14 de março, minhas anotações estão na pasta notes. me ajuda a memorizar tudo?"),
    (True, "I have to learn the stuff in the folder notes for school. Can you make lessons and quizzes so I really remember it?"),
    (True, "Tengo examen de biología el 14 de marzo. Quiero estudiar con los apuntes de la carpeta notes, ¿me ayudas?"),
    (True, "I want to learn the basics of music theory over the next weeks and keep track of what I have really mastered."),
    (False, "Summarize notes/photosynthesis.txt in one sentence for me."),
    (False, "Fix the spelling in notes/photosynthesis.txt, please.")]


def ask(job):
    want, text = job
    with tempfile.TemporaryDirectory(prefix="start-test-") as folder:
        (Path(folder) / "notes").mkdir()
        (Path(folder) / "notes/photosynthesis.txt").write_text(NOTES, "utf-8")
        done = subprocess.run(
            [shutil.which("claude"), "-p", text, "--output-format", "stream-json", "--verbose", "--max-turns", "3", "--no-session-persistence",
             "--strict-mcp-config", "--permission-mode", "default", "--allowedTools", "Skill",
             "--disallowedTools", "Bash PowerShell Write Edit NotebookEdit WebSearch WebFetch Agent"],
            capture_output=True, text=True, encoding="utf-8", cwd=folder, timeout=180,
            env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")})
    started = any(c.get("type") == "tool_use" and c["name"] == "Skill" and "from-zero-to-hero" in json.dumps(c["input"])
                  for line in done.stdout.split("\n") if line.startswith('{"type":"assistant"') for c in json.loads(line)["message"]["content"])
    return started == want, f"{'ok  ' if started == want else 'BAD '} started: {started!s:5} | {text}"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(ask, ASK))
    print("\n".join(r[1] for r in results))
    sys.exit(0 if all(r[0] for r in results) else 1)
