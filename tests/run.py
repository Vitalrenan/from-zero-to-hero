"""Runs all tests, side by side:  python tests/run.py [part of a name]

Every class of every file is a job of its own, so a slow file does not hold the others up.
"""
import ast
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOW = ("Office", "ValuesA", "ValuesB", "ValuesC", "AnyCourse", "Exam", "Server", "Stuck", "Anything", "Mistakes", "Damage", "Students", "Forecast", "Show", "Numbers", "NewVersion", "Files", "Marks", "Blocks", "OldCourse", "PracticeAndReview", "Training", "StoryA", "StoryB", "WhoTrains", "TheCurve")     # these start first


def jobs():
    """[(file, class)]"""
    out = []
    for path in sorted(HERE.glob("test_*.py")):
        for x in ast.parse(path.read_text("utf-8")).body:
            if isinstance(x, ast.ClassDef) and any(isinstance(y, ast.FunctionDef) and y.name.startswith("test") for y in x.body):
                out.append((path, x.name))
    return sorted(out, key=lambda j: SLOW.index(j[1]) if j[1] in SLOW else len(SLOW))


def one(job):
    path, name = job
    start = time.time()
    done = subprocess.run([sys.executable, "-X", "utf8", str(path), name], capture_output=True, text=True, encoding="utf-8", cwd=HERE)
    return f"{path.stem} {name}", done.returncode, done.stderr + done.stdout, time.time() - start


if __name__ == "__main__":
    start, some = time.time(), [j for j in jobs() if all(x in f"{j[0].stem} {j[1]}" for x in sys.argv[1:])]
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) * 2 // 3)) as pool:
        results = sorted(pool.map(one, some))
    count = 0
    for name, code, text, seconds in results:
        n = re.search(r"Ran (\d+) test", text)
        count += int(n[1]) if n else 0
        if code or seconds > 8:
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name:30} {n[1] if n else '?':>3} tests  {seconds:4.1f} s")
        if code:
            print(text if len(text) < 6000 else text[:4000] + "\n…\n" + text[-1500:])
    bad = sum(r[1] != 0 for r in results)
    left = [name for name, _, text, _ in results if "skipped" in text]
    print(f"{f'All {count} tests passed' if not bad else f'{bad} classes with errors'} in {time.time() - start:.1f} s"
          + (f". Some tests were skipped, because a program or a package is missing or open: {', '.join(left)}" if left else ""))
    sys.exit(1 if bad else 0)
