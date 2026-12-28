"""Makes the file to share:  python dev/package.py <folder>

Only the files of the skill that are in git, and the licence. It stops when something in it looks like a person or a computer.
"""
import getpass
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "plugin/skills/from-zero-to-hero"
PERSON = [r"[A-Za-z]:[\\/]Users[\\/]\w", r"/(?:home|Users)/[a-z]\w+/", r"[\w.+-]+@[\w-]+\.[a-z]{2,}"]


def main(to):
    git = lambda *a: subprocess.run(["git", "-C", str(SKILL), *a], capture_output=True, check=True).stdout
    if git("status", "--porcelain"):
        sys.exit("There are changes that are not in git. Commit first.")
    names = [n for n in git("ls-files").decode("utf-8").split("\n") if n] + ["LICENSE"]
    look, found = re.compile("|".join([*PERSON, rf"\b{re.escape(getpass.getuser())}\b"]), re.I), []
    path = Path(to) / f"{SKILL.name}.skill"
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            data = ((REPO if n == "LICENSE" else SKILL) / n).read_bytes()
            if not n.endswith(".woff2"):
                found += [f"{n}: {m[0]}" for m in look.finditer(data.decode("utf-8"))]
            z.writestr(f"{SKILL.name}/{n}", data)
    if found:
        sys.exit("This looks like a person or a computer:\n" + "\n".join(found))
    path.write_bytes(memory.getvalue())
    print(f"{path}: {len(names)} files, {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
