"""Does Claude open the first questions as forms? Uses the `claude` command and some of its budget (about 0.5 USD):
  python dev/form_test.py [--empty]

--empty: a folder without files, stops after the first form.

The script is the student: it gets the forms in the way an editor gets them, prints them, answers, and stops when profile.json is there.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SKILL = REPO / "plugin/skills/from-zero-to-hero"
sys.path.insert(0, str(SKILL / "scripts"))
from parts import files                                                     # noqa: E402
SAY = [(r"estudar", None), (r"para qu[eê]", "prova em 14 de março"), (r"tempo", "20 minutos"), (r"profiss", "Gerente administrativo"),
       (r"hobb", "Cozinhar, Viajar"), (r"você vive|você mora", "Recife, Brasil"), (r"visitar|morar", "Quioto, Japão")]


def answer(q):
    said = next((a for pattern, a in SAY if re.search(pattern, q["question"], re.I)), None)
    return said or q["options"][0]["label"]


def main():
    empty = "--empty" in sys.argv
    folder, forms = Path(tempfile.mkdtemp(prefix="form-test-")).resolve(), []
    if not empty:
        shutil.copytree(REPO / "dev/samples/notes", folder / "anotacoes")
    run = subprocess.Popen(
        [shutil.which("claude"), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--max-turns", "30", "--permission-prompt-tool", "stdio",
         "--strict-mcp-config", "--permission-mode", "acceptEdits", "--add-dir", str(SKILL), "--allowedTools", "Skill Read Glob Grep Write Edit Bash(python:*) Bash(ls:*) Bash(cd:*)",
         "--disallowedTools", "WebSearch WebFetch Agent"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", cwd=folder,
        env={k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")})
    clock = threading.Timer(300, run.kill)
    clock.start()

    def send(x):
        run.stdin.write(json.dumps(x) + "\n")
        run.stdin.flush()

    try:
        send({"type": "user", "message": {"role": "user", "content": "Me ajude a estudar com a skill from-zero-to-hero" if empty else "quero estudar"}})
        for line in run.stdout:
            x = json.loads(line) if line.startswith("{") else {}
            if x.get("type") == "assistant":
                for c in x["message"]["content"]:
                    print("  >", c["text"] if c["type"] == "text" else f"[{c['name']}]" if c["type"] == "tool_use" else "…")
            elif x.get("type") == "control_request" and x["request"]["subtype"] == "can_use_tool":
                r, good = x["request"], {"behavior": "deny", "message": "Not in this test."}
                if r["tool_name"] == "AskUserQuestion":
                    qs = r["input"]["questions"]
                    forms.append(qs)
                    for q in qs:
                        print(f"FORM {len(forms)} [{q['header']}] {q['question']}\n       " + " / ".join(o["label"] for o in q["options"]) + f"   (several: {q.get('multiSelect')})")
                    good = {"behavior": "allow", "updatedInput": {**r["input"], "answers": {q["question"]: answer(q) for q in qs}}}
                elif "mastery.py" in str(r["input"].get("command")):        # the commands of the skill, in the folder of this test
                    good = {"behavior": "allow", "updatedInput": r["input"]}
                send({"type": "control_response", "response": {"subtype": "success", "request_id": x["request_id"], "response": good}})
            elif x.get("type") == "result":
                print(f"  ({x.get('total_cost_usd', 0):.2f} USD)")
                break
            if any(folder.glob("*/profile.json")) or empty and forms:
                break
        if empty:
            good = bool(forms) and len(forms[0]) == 3 and not any(folder.rglob("course.json"))
            print("ok" if good else "BAD: no form with 3 questions")
            return 0 if good else 1
        path, found = next(iter(folder.glob("*/profile.json")), None), []
        p = files.read_profile(path, found) if path else {}
        d = json.loads((path.parent / "course.json").read_text("utf-8")) if path else {}
        print(json.dumps(p, ensure_ascii=False), {k: d.get(k) for k in ("goal", "exam_date", "minutes_a_day")})
        good = len(forms) >= 2 and not found and set(files.answers(p).values()) == {"career", "hobbies", "places"} and "interests" not in p and d.get("minutes_a_day") == 20
        print("ok" if good else f"BAD: {len(forms)} forms, {[f.text for f in found]}")
        return 0 if good else 1
    finally:
        clock.cancel()
        run.kill()
        run.wait()
        shutil.rmtree(folder, ignore_errors=True)
        for p in (Path.home() / ".claude" / "projects").glob("*" + re.sub(r"[^A-Za-z0-9]", "-", folder.name)):     # only the talk of this test
            shutil.rmtree(p, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
