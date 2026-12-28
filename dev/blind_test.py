"""Are the questions fair? A fresh Claude session answers them from the text of the course, without the solutions.

python dev/blind_test.py [course folder ...] [--model sonnet]        (uses a little of the Claude budget, about 0.1 to 0.3 USD a course)
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "plugin/skills/from-zero-to-hero"
sys.path.insert(0, str(SKILL / "scripts"))
from parts.blind import compare, sheet                                      # noqa: E402
from parts.files import Course                                              # noqa: E402


def one(folder, model):
    c = Course(folder)
    some = list(c.questions.values())
    text = "\n\n".join(f"## {w} {x['title']}\n{x['text']}" for w, x in c.raw.items())
    pages = "\n\n".join(p.read_text("utf-8") for p in sorted(Path(folder).glob("3-course/M*/*.md")))
    ask = ("Below are the files of a course, its pages, and a sheet with questions. Answer every question, only from this text. "
           "Your whole answer is the lines in the form that the sheet describes, one for every question, without any other word.\n\n"
           f"<files>\n{text}\n</files>\n\n<pages>\n{pages}\n</pages>\n\n<sheet>\n" + "\n".join(sheet(c, some)) + "\n</sheet>")
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json", "--tools", "", "--strict-mcp-config", "--no-session-persistence"],
                              input=ask, capture_output=True, text=True, encoding="utf-8", cwd=empty, timeout=580, shell=sys.platform == "win32")
    try:
        d = json.loads(done.stdout)
    except ValueError:
        return f"{folder.name}: no answer. {done.stdout[-300:]} {done.stderr[-300:]}", 0
    lines, same, n = compare(some, d.get("result", ""), {w: f"{x['title']} {x['text']}" for w, x in c.raw.items()})
    return "\n".join([folder.name, *("  " + x for x in lines), f"  {same} of {n} the same ({same / n:.1%}), {d.get('total_cost_usd', 0):.2f} USD"]), d.get("total_cost_usd", 0)


if __name__ == "__main__":
    args = sys.argv[1:]
    model = args.pop(args.index("--model") + 1) if "--model" in args else "sonnet"
    folders = [Path(a) for a in args if a != "--model"] or sorted((REPO / "tests" / "courses").iterdir())
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda f: one(f, model), folders))
    print("\n".join(text for text, _ in results), f"\ntogether {sum(x for _, x in results):.2f} USD")
