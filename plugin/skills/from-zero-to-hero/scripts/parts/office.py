"""PowerPoint and old Office files -> files that Python can read. Uses Microsoft Office on Windows, or LibreOffice.

The program runs hidden, in its own process and with a time limit. Macros never run. It gets a copy, so the file of
the student never changes. A PowerPoint that the student has open stays open.
"""
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PROGRAM = {".ppt": "PowerPoint", ".pptx": "PowerPoint", ".xls": "Excel", ".doc": "Word", ".docx": "Word"}
NEW = {".ppt": ".pptx", ".xls": ".xlsx", ".doc": ".docx"}                   # old type: the new type with the same content
EXE = {"PowerPoint": "POWERPNT.EXE", "Excel": "EXCEL.EXE", "Word": "WINWORD.EXE"}
HIDDEN = {"creationflags": 0x08000000} if os.name == "nt" else {}           # no black window
LIMIT = 90                                                                  # seconds for one file, and 3 more for every MB
CHILD = str(Path(__file__).resolve())


def can(suffix):
    """Is there a program for this file type?"""
    from .setup import libreoffice, office, package
    return PROGRAM.get(suffix) in (office() if package("pywin32") else ()) or bool(libreoffice())


def locked(path):
    """Does an old Office file need a password? The start of its main part says it, so no program has to wait for the password."""
    data = path.read_bytes()
    if data[:4] != b"\xd0\xcf\x11\xe0":
        return False
    if path.suffix.lower() == ".ppt":
        return bool(re.search(rb"\x00\x00\xf6\x0f.{4}\x14\x00\x00\x00\xdf\xc4\xd1\xf3", data, re.S))
    for i in range(512, len(data) - 40, 512):                               # every part starts at a multiple of 512
        if path.suffix.lower() == ".doc" and data[i:i + 2] == b"\xec\xa5":
            return bool(data[i + 11] & 1)
        if path.suffix.lower() == ".xls" and data[i:i + 2] == b"\x09\x08" and data[i + 5:i + 8] in (b"\x06\x05\x00", b"\x05\x05\x00"):
            at = i + 4 + data[i + 2] + 256 * data[i + 3]
            at += 4 if data[at:at + 2] == b"\x86\x00" else 0
            return data[at:at + 2] == b"\x2f\x00"
    return False


def convert(jobs):
    """[(file, wanted types)] -> yields (file, {type: new file}) or (file, reason), as soon as each one is ready.
    The new files are in a temporary folder: move them away before you ask for the next one."""
    from .setup import libreoffice, office, package
    have, libre = office() if package("pywin32") else [], libreoffice()
    done, groups = queue.Queue(), {}
    for path, want in jobs:
        program = PROGRAM[path.suffix.lower()]
        groups.setdefault(program if program in have else "LibreOffice", []).append((path, want))
    temp = Path(tempfile.mkdtemp(prefix="mastery-office-"))
    try:
        for program, some in groups.items():
            work = _libre if program == "LibreOffice" else _office
            threading.Thread(target=_safe, args=(work, libre if work is _libre else program, some, temp / program, done), daemon=True).start()
        for _ in jobs:
            yield done.get()
    finally:
        for _ in range(10):                                                 # a program that was just stopped holds its file for a moment
            shutil.rmtree(temp, ignore_errors=True)
            if not temp.exists():
                break
            time.sleep(.3)


def _safe(work, program, jobs, folder, done):
    """Every job gets an answer, also after an error that nobody expected."""
    left = {id(path): path for path, _ in jobs}

    def put(path, result):
        if left.pop(id(path), None) is not None:
            done.put((path, result))

    try:
        folder.mkdir(parents=True)
        copies = []
        for n, (path, want) in enumerate(jobs):
            copy = folder / f"{n}{path.suffix.lower()}"
            shutil.copyfile(path, copy)
            copies.append((path, copy, {t: folder / f"{n}-new{t}" for t in want}, LIMIT + 3 * copy.stat().st_size / 1e6))
        work(program, copies, put, folder)
    except Exception as e:
        for path in list(left.values()):
            put(path, f"the program did not work ({type(e).__name__})")
    for path in list(left.values()):
        put(path, "the program did not answer")


def _libre(program, jobs, put, folder):
    if not program:
        raise FileNotFoundError("LibreOffice")
    for path, copy, want, limit in jobs:
        for kind, new in want.items():
            p = subprocess.Popen([program, "--headless", "--norestore", "--nolockcheck", f"-env:UserInstallation={(folder / 'profile').as_uri()}",
                                  "--convert-to", kind[1:], "--outdir", str(folder / "out"), str(copy)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, start_new_session=os.name != "nt", **HIDDEN)
            try:
                p.wait(limit)
            except subprocess.TimeoutExpired:
                _stop(p)
            made = folder / "out" / (copy.stem + kind)
            if made.exists():
                made.replace(new)
        made = {k: v for k, v in want.items() if v.exists()}
        put(path, made or "LibreOffice could not open it")


def _office(program, jobs, put, folder):
    """Starts a child process for one Office program. After a file that takes too long, a new child does the rest."""
    while jobs:
        child = subprocess.Popen([sys.executable, "-X", "utf8", CHILD, program], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, encoding="utf-8", **HIDDEN)
        lines = queue.Queue()
        reader = threading.Thread(target=lambda c=child, q=lines: [q.put(x) for x in c.stdout] + [q.put(None)], daemon=True)
        reader.start()
        child.stdin.write(json.dumps([(str(copy), {k: str(v) for k, v in want.items()}) for _, copy, want, _ in jobs]))
        child.stdin.close()
        mine, n, bad = [], 0, None
        while n < len(jobs):
            try:
                line = lines.get(timeout=jobs[n][3])
            except queue.Empty:
                bad = "the program took too long. It may be waiting for a password"
                break
            if line is None:
                bad = "the program closed itself"
                break
            answer = json.loads(line)
            if "mine" in answer:
                mine = answer["mine"]
                continue
            path, _, want, _ = jobs[n]
            put(path, {k: v for k, v in want.items() if v.exists()} or f"{program} could not open it")
            n += 1
        if not bad:
            try:
                child.wait(30)
            except subprocess.TimeoutExpired:
                bad = "the program did not close itself"
        if bad:
            _stop(child, *mine)                                             # only what this function started
            if n < len(jobs):
                put(jobs[n][0], bad)
                n += 1
        reader.join(5)
        if not reader.is_alive():
            child.stdout.close()
        jobs = jobs[n:]


def _stop(child, *more):
    """Stops a program that this module started, with everything that it started."""
    for pid in (child.pid, *more):
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, **HIDDEN)
        else:
            import signal
            try:
                os.killpg(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
    try:
        child.wait(10)
    except subprocess.TimeoutExpired:
        pass


# The child process. It talks to Office and prints one line for every file.

def _running(program):
    """{process: its command line}. "-Embedding" = a script started it, not a person. None = it is closing itself just now."""
    import win32com.client
    found = win32com.client.GetObject("winmgmts:").ExecQuery(f"SELECT ProcessId, CommandLine FROM Win32_Process WHERE Name = '{EXE[program]}'")
    return {p.ProcessId: p.CommandLine and p.CommandLine.lower() for p in found}


def _child(program):
    import win32com.client
    jobs, before = json.load(sys.stdin), _running(program)
    for _ in range(20):                                                     # after an earlier run, PowerPoint needs a few seconds to go
        if all(x and "embedding" not in x for x in before.values()):
            break
        time.sleep(.25)
        before = _running(program)
    app = win32com.client.DispatchEx(program + ".Application")
    mine = [pid for pid, line in _running(program).items() if pid not in before and "embedding" in (line or "")]
    # empty: the student has PowerPoint open, and there is only one PowerPoint. It must stay open
    print(json.dumps({"mine": mine}), flush=True)
    rules, app.AutomationSecurity = app.AutomationSecurity, 3               # macros never run
    if mine:
        app.DisplayAlerts = {"PowerPoint": 1, "Excel": False, "Word": 0}[program]
    try:
        for n, (path, want) in enumerate(jobs):
            try:
                {"PowerPoint": _powerpoint, "Excel": _excel, "Word": _word}[program](app, path, want)
                print(json.dumps({"n": n}), flush=True)
            except Exception as e:
                print(json.dumps({"n": n, "error": str(e)[:300]}), flush=True)
    finally:
        if mine:
            app.Quit()
        else:
            app.AutomationSecurity = rules


def _powerpoint(app, path, want):
    p = app.Presentations.Open(path, -1, 0, 0)                              # read only, no window
    try:
        if ".pptx" in want:
            p.SaveCopyAs(want[".pptx"], 24)
        if ".pdf" in want:
            for slide in p.Slides:                                          # only in this copy: a hidden slide is not in a PDF
                if slide.SlideShowTransition.Hidden:
                    slide.SlideShowTransition.Hidden = 0
            p.SaveAs(want[".pdf"], 32)
    finally:
        p.Saved = -1                                                        # ask nobody to save it
        p.Close()


def _excel(app, path, want):
    b = app.Workbooks.Open(path, 0, True, None, "-", "-", True)             # no links, read only. The wrong password gives an error, not a window
    try:
        b.SaveAs(want[".xlsx"], 51)
    finally:
        b.Close(False)


def _word(app, path, want):
    d = app.Documents.Open(path, False, True, False, "-")
    try:
        if ".docx" in want:
            d.SaveAs2(want[".docx"], 16)
        if ".pdf" in want:
            d.SaveAs2(want[".pdf"], 17)
    finally:
        d.Close(0)


if __name__ == "__main__":
    _child(sys.argv[1])
