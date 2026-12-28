"""The files of the student -> 2-raw-content: the text of every page, the language, and a report that explains every page.

Only new and changed files are read. What Claude saw in a picture, and every correction by hand, stays for all pages
that did not change. The memory of this part is pages.json: a fingerprint of every file and of every page.
"""
import collections
import hashlib
import json
import re
from pathlib import Path

from . import changes, office, pictures, sources
from .files import LANGUAGES, PAGE, SOURCE, pages as addresses, read_raw
from .setup import TYPES, package

LATER = "> Picture: not seen yet"
NOTES = "new.md"
PART_PAGES, PART_SIZE = 50, 60_000                                          # pages and letters in one raw file, so Claude can open it at once
MANY = 40                                                                   # more pages with pictures than this: module by module
SURE = 25                                                                   # words that the language check needs. Tested with 1,491 pieces
NAMES = {"en": "English", "es": "Spanish", "pt-BR": "Portuguese", "fr": "French", "it": "Italian", "de": "German"}

COMMON = {   # common words of six languages. The first three are ready
    "en": "the of and to is that for it was with are be by on this which not have from or an were has their as at its can you how what if",
    "es": "el los las del y en una es con su al lo fue pero sus son sobre también entre está han cuando muy desde sin hasta la más como o se por un que de para no si qué cómo hay",
    "pt-BR": "os do da das em um uma é com seu sua ao não são na no nos nas foi pelo pela mais também às à ou entre está como o e se por num numa isso que de para mas quando você há a",
    "fr": "le les des et est une dans qui pour sur avec aux du ce sont pas ou il elle ses cette au par plus que un la en se de ne vous à",
    "it": "il di che è della per una sono con nel alla dei gli delle dal più anche si non lo un la del e i in da al se come a",
    "de": "der die und das ist ein eine den von zu mit auf für des nicht dem im sich als auch es an um wird sind oder wie"}
COMMON = {k: set(v.split()) for k, v in COMMON.items()}
ONLY = {k: v - set().union(*(x for j, x in COMMON.items() if j != k)) for k, v in COMMON.items()}


def language(text, least=.05):
    """en, es, pt-BR, fr, it or de. `?` = not sure. `least` = how many of the words must be common words of the language."""
    low = re.sub(r"\S+[/@]\S+|www\.\S+", " ", text.lower())                # links are not words
    words = collections.Counter(re.findall(r"[^\W\d_]+", low))
    score = {k: sum(words[w] for w in ONLY[k]) + .3 * sum(words[w] for w in COMMON[k] - ONLY[k]) for k in COMMON}
    for k, letters in (("pt-BR", "[ãõ]"), ("es", "[ñ¿¡]"), ("de", "[ßäü]")):
        score[k] += len(re.findall(letters, low))
    a, b = sorted(score, key=score.get, reverse=True)[:2]
    return a if score[a] > 1.15 * score[b] and score[a] >= least * sum(words.values()) else "?"


def write(path, text):
    """Only when something changed, and never half a file."""
    data = text.encode("utf-8", "replace")
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    new.write_bytes(data)
    new.replace(path)
    return True


def natural(name):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", name.lower())]


def ranges(where):
    """p1, p2, p3, p7 -> p1 to p3, p7"""
    out = []
    for w in where:
        m = re.fullmatch(r"(.*?p)(\d+)", w)
        if m and out and out[-1][0] == m[1] and out[-1][2] == int(m[2]) - 1:
            out[-1][2] += 1
        else:
            out.append([m[1], int(m[2]), int(m[2])] if m else [w, None, None])
    return ", ".join(a if b is None else f"{a}{b}" if b == c else f"{a}{b} to {a}{c}" for a, b, c in out)


class Raw:
    """The folder 2-raw-content."""

    def __init__(self, folder):
        self.folder, self.path = Path(folder), Path(folder) / "2-raw-content"
        self.pictures = self.path / "pictures"
        self.top, self.report = self._report()
        self.state = self._state()
        self.moved, self.fresh = {}, []                                     # {old address: new address}, pages with new content

    def _state(self):
        try:
            known = json.loads((self.path / "pages.json").read_text("utf-8"))["sources"]
            state = {k: v for k, v in known.items() if re.fullmatch(SOURCE, k) and isinstance(v, dict) and v.get("file") and isinstance(v.get("marks", {}), dict)}
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            state = {}
        for path in sorted(self.path.glob("S*.md")):                        # without the memory, the raw files know their source
            top = read_raw(path, [])
            if top.get("source") and top["source"] not in state and top.get("file"):
                state[top["source"]] = {"file": top["file"], "fingerprint": top.get("fingerprint", ""), "marks": {}}
        return state

    def _report(self):
        """{source: its lines}. Lines are kept as they are, so an answer by hand stays."""
        top, blocks, now = [], {}, None
        path = self.path / "report.md"
        for line in path.read_text("utf-8", "replace").splitlines() if path.exists() else ():
            m = re.match(rf"({SOURCE})(?=[-\s|]|$)", line)
            now = m[1] if m else now
            (blocks.setdefault(now, []) if now else top).append(line.rstrip())
        return [x for x in top if x], {k: [x for x in v if x] for k, v in blocks.items()}

    def files(self, sid):
        return [p for p in (self.path / f"{sid}.md", *sorted(self.path.glob(f"{sid}-part-*.md"))) if p.exists()]

    def read(self, sid):
        """{address: (title, text, file)} of one source."""
        out = {}
        for path in self.files(sid):
            for where, p in read_raw(path, [])["pages"].items():
                out.setdefault(where, (p["title"], p["text"].strip("\n"), path.name))
        return out

    def store(self, sid, pages):
        """pages: [(address, title, text)] -> raw files with 50 pages each."""
        groups, size = [[]], 0
        for p in pages:
            if groups[-1] and (len(groups[-1]) >= PART_PAGES or size + len(p[2]) > PART_SIZE):
                groups.append([])
                size = 0
            groups[-1].append(p)
            size += len(p[2])
        names = [f"{sid}.md"] if len(pages) == 1 and pages[0][0] == sid else [f"{sid}-part-{n:02}.md" for n in range(1, len(groups) + 1)] if pages else []
        for old in self.files(sid):
            if old.name not in names:
                old.unlink()
        for name, some in zip(names, groups):
            self.put(sid, self.path / name, some)

    def put(self, sid, path, pages):
        s = self.state[sid]
        numbers = [int(m[1]) for w, _, _ in pages for m in [re.search(r"-p(\d+)$", w)] if m]
        top = ["---", f"source: {sid}", f"file: {s['file']}", f"language: {s.get('language', '?')}", f"fingerprint: {s['fingerprint']}"]
        top += [f"pages: {numbers[0]}-{numbers[-1]}"] if numbers else []
        body = [f"## {w}{' · ' + title if title else ''}\n{text}".rstrip() + "\n" for w, title, text in pages]
        write(path, "\n".join([*top, "---", "", *body]))

    def change(self, sid, new):
        """new: {address: (title, text)}. Only these pages change, every page stays in its file."""
        for path in self.files(sid):
            pages = read_raw(path, [])["pages"]
            if new is None or any(w in new for w in pages):
                self.put(sid, path, [(w, *(new or {}).get(w, (p["title"], p["text"].strip("\n")))) for w, p in pages.items()])

    def facts(self, where):
        """The results of one address in the report."""
        sid = where.split("-")[0]
        for line in self.report.get(sid, ()):
            first, *rest = [x.strip() for x in line.split("|")]
            if first == where:
                return rest[1:] if where == sid else rest
        return []

    def set_facts(self, where, facts):
        sid = where.split("-")[0]
        for i, line in enumerate(self.report.get(sid, ())):
            first, *rest = [x.strip() for x in line.split("|")]
            if first == where:
                self.report[sid][i] = " | ".join([where, *(rest[:1] if where == sid else []), *facts])

    def save(self):
        if not self.report and not self.state:
            return
        order = sorted(self.report, key=natural)
        write(self.path / "report.md", "\n".join([*self.top, *(x for sid in order for x in self.report[sid])]) + "\n")
        state = {k: self.state[k] for k in sorted(self.state, key=natural)}
        lines = ",\n".join(f'"{k}": {json.dumps(v, ensure_ascii=False)}' for k, v in state.items())
        write(self.path / "pages.json", '{"about": "Made by `extract`. Do not change it.", "sources": {\n' + lines + "\n}}\n")

    # what Claude saw

    def by_hand(self):
        """Somebody wrote about a picture in the raw file itself, not in new.md: this is fine, too."""
        for sid, s in self.state.items():
            top = next((read_raw(p, []) for p in self.files(sid)), {})
            if s.get("language") == "?" and top.get("language") in LANGUAGES:
                self.new_language(sid, top["language"])
            if any("picture: later" in line for line in self.report.get(sid, ())):
                for where, (_, text, _) in self.read(sid).items():
                    facts = self.facts(where)
                    if "picture: later" in facts and LATER not in text and re.search(r"^>", text, re.M):
                        photo = "photo ✔" if s.get("unit") == "photo" else "picture ✔"
                        self.set_facts(where, [photo if x == "picture: later" else x for x in facts])

    def new_language(self, sid, lang):
        """Somebody knows the language of a source now. It stands at the top of every raw file, and in the report."""
        self.state[sid].pop("guess", None)
        self.state[sid]["language"] = lang
        self.change(sid, None)
        head = [x for x in self.facts(sid) if x not in (*LANGUAGES, "?")]
        at = 1 if head and re.fullmatch(r"\d+ \w+", head[0]) else next((i for i, x in enumerate(head) if x.startswith(("ask: ", "not readable: ", "skipped: "))), len(head))
        self.set_facts(sid, [*head[:at], lang, *head[at:]])

    def merge(self):
        """Moves the text of new.md into the raw files. Returns (addresses that are done, complaints)."""
        path = self.path / NOTES
        if not path.exists():
            return [], []
        blocks, now, bad, done = [], None, [], []
        for n, line in enumerate(path.read_bytes().decode("utf-8-sig", "replace").splitlines(), 1):
            m = re.match(r"##\s+(\S+)(?:\s+·\s*(.*))?$", line)
            if m:
                now = [m[1], m[2], [], n]
                blocks.append(now)
            elif now:
                now[2].append(line.rstrip())
            elif line.strip():
                bad.append(f"{NOTES}:{n}  text before the first page. Start every page with `## S01-p12`.")
        left = []
        new, facts = collections.defaultdict(dict), {}
        for where, title, lines, n in blocks:
            problem = self._note(where, title, lines, new, facts)
            if problem:
                bad.append(f"{NOTES}:{n}  {problem}")
                left += [f"## {where}{' · ' + title if title else ''}", *lines]
            else:
                done.append(where)
        for sid, pages in new.items():
            self.change(sid, pages)
        for where, some in facts.items():
            self.set_facts(where, some)
        self.save()
        if left:
            write(path, "\n".join(left) + "\n")
        elif not bad:
            path.unlink()
        return done, bad

    def _note(self, where, title, lines, new, facts):
        sid = where.split("-")[0]
        if sid not in self.state:
            return f"`{where}` is not a source of this course."
        old = {**self.read(sid), **{k: (*v, "") for k, v in new.get(sid, {}).items()}}
        said, seen, results, lang = [], [], [], None
        for line in lines:
            m = re.match(r"(language|skipped|ask|not readable):\s*(.+)$", line)
            if m and m[1] == "language":
                lang = m[2].strip()
            elif m:
                results.append(f"{m[1]}: {m[2].strip().replace('|', '/')}")
            elif line.startswith(">"):
                seen.append(line)
            else:
                said.append(line)
        while said and not said[-1].strip():
            said.pop()
        while said and not said[0].strip():
            said.pop(0)
        if lang and lang not in LANGUAGES:
            return f"`language: {lang}` must be en, es or pt-BR."
        before = facts.get(where, self.facts(where))
        if where not in old and (said or seen):
            why = next((x for x in before if x.startswith("skipped")), "")
            return f"`{where}` is not in the raw content{f' ({why})' if why else ''}. Use the address above the picture."
        if not (said or seen or results or lang):
            return f"`{where}` is empty."
        if not lang and said and self.state[sid].get("language", "?") == "?" and sources.words(" ".join(said)) >= SURE:
            lang = next((x for x in [language(" ".join(said))] if x in LANGUAGES), None)
        if lang:
            self.new_language(sid, lang)
            before = facts.get(where, self.facts(where))
        if said or seen or results:
            if where in old:
                own_title, text, _ = old[where]
                was = [x for x in text.split("\n") if not x.startswith(">")] if text else []
                while was and not was[-1].strip():
                    was.pop()
                kept = [*was, *(x for x in said if x not in was or not x.strip())] if "text ✔" in before else said or was
                kept += [""] if kept and seen else []
                new[sid][where] = (title if title is not None else own_title, "\n".join(kept + seen))
            photo = self.state[sid].get("unit") == "photo"
            after = [x for x in before if x not in ("picture: later", "picture ✔", "photo ✔") and not (results and x.startswith(("ask: ", "not readable: ", "skipped: ")))]
            after += [("photo ✔" if photo else "picture ✔")] if said or seen else []
            languages = [x for x in after if x in (*LANGUAGES, "?")]
            facts[where] = [*(x for x in after if x not in languages), *results] if "-" in where else [*(x for x in after if x not in languages), *languages, *results]
        return None


# one run

def run(folder, look="", big=False):
    """Returns (lines for Claude, 1 if something could not be read)."""
    raw, out = Raw(folder), []
    before = {w for sid in raw.state for w in raw.read(sid)}
    raw.by_hand()
    done, bad = raw.merge()
    if done:
        out.append(f"{len(done)} page{'s' if len(done) > 1 else ''} from {NOTES} went into the raw files")
    out += bad
    news, unknown, failed = _read_all(raw)
    out += news
    for name in unknown:
        out.append(f"Not read: {name}. This type is not known. Ask for a PDF, or a photo as JPG or PNG")
    out += _course_language(raw)
    raw.save()
    if not raw.state:
        return [*out, "There is no file in 1-sources yet."], 1
    out += changes.after_extract(folder, before, raw.moved, raw.fresh) if news else []
    out += _questions(raw)
    out += _look(raw, look, big, bool(news))
    if done and not any(later(raw)):
        out.append("No picture is left. Now run `check raw`")
    if not (done or bad or news or unknown):
        out.insert(0, "Nothing new: every file is read.")
    return out, 1 if failed or bad else 0


def _scan(raw):
    """({name: file}, names of other files) in 1-sources."""
    root, known, other = raw.folder / "1-sources", {}, []
    for f in sorted(root.rglob("*"), key=lambda f: natural(f.relative_to(root).as_posix())):
        name = f.relative_to(root).as_posix().replace("|", "¦")
        if f.is_file() and not f.name.startswith((".", "~$")):
            if f.suffix.lower() in TYPES:
                known[name] = f
            elif f.name.lower() not in ("thumbs.db", "desktop.ini"):
                other.append(name)
    return known, other


def _mark(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()[:16]


def _read_all(raw):
    files, other = _scan(raw)
    out, failed, jobs, wait = [], 0, [], {}
    marks = {}
    for name, f in files.items():
        try:
            marks[name] = _mark(f)
        except OSError as e:
            out.append(f"{name}: cannot be opened ({e.strerror}). Is it open in another program? Close it and run `extract` again")
            failed += 1
    by_name = {s["file"]: sid for sid, s in raw.state.items()}
    by_mark = {s["fingerprint"]: sid for sid, s in raw.state.items() if s["file"] not in files}
    numbers = [int(sid[1:]) for sid in raw.state]
    new = []
    for name, mark in marks.items():
        sid = by_name.get(name)
        if sid is None and mark in by_mark:                                 # the same file with a new name
            sid = by_mark.pop(mark)
            out.append(f"{sid} {name}: this file had the name {raw.state[sid]['file']} before")
            raw.state[sid]["file"] = name
            raw.change(sid, None)
            raw.report[sid][0] = " | ".join([sid, name, *raw.facts(sid)]) if raw.report.get(sid) else f"{sid} | {name}"
        if sid is None:
            numbers.append(max(numbers, default=0) + 1)
            sid = f"S{numbers[-1]:02}"
            if numbers[-1] > 999:
                out.append("More than 999 files. Please join them, or make two courses.")
                return out, other, 1
        elif not _again(raw, sid, mark, files[name], files):
            continue
        new.append((sid, name, mark))
    twins = {}                                                              # slides.pptx and slides.pdf: one document, read once
    for sid, name, mark in new:
        f = files[name]
        if f.suffix.lower() in office.PROGRAM:
            pdf = _twin(f, files)
            if pdf:
                twins[pdf] = sid
    seen = {s["fingerprint"]: k for k, s in raw.state.items() if s["file"] in marks and marks[s["file"]] == s["fingerprint"]}
    order = sorted(new, key=lambda x: x[1] in twins)
    for sid, name, mark in order:
        f, suffix = files[name], files[name].suffix.lower()
        if mark in seen and seen[mark] != sid:
            _skip(raw, sid, name, mark, f"skipped: the same file as {seen[mark]}")
            out.append(f"{sid} {name}: the same file as {seen[mark]}, so it is not read again")
            continue
        seen[mark] = sid
        task = {"sid": sid, "name": name, "mark": mark, "file": f, "twin": files.get(next((p for p, s in twins.items() if s == sid), None))}
        if name in twins:                                                   # the PDF of a PowerPoint or Word file that was read just now
            wait[name] = task
        elif suffix in office.NEW and (task["twin"] is None or office.can(suffix)) and not office.locked(f):
            jobs.append((task, [office.NEW[suffix], *([".pdf"] if suffix != ".xls" and task["twin"] is None else [])]))
        elif suffix in office.NEW and task["twin"] is not None:
            _skip(raw, sid, name, mark, f"skipped: {f.stem}.pdf is read instead")
            out.append(f"{sid} {name}: the PDF with the same name is read instead")
        else:
            failed += _one(raw, task, f, None, out, jobs)
    by_file = {id(t["file"]): t for t, _ in jobs}
    for f, made in office.convert([(t["file"], want) for t, want in jobs]) if jobs else ():
        task = by_file[id(f)]
        failed += _one(raw, task, f, made, out, None)
        raw.save()
    for name, task in wait.items():
        partner = raw.state.get(twins[name], {})
        if partner.get("pdf") == f"1-sources/{name}":
            _skip(raw, task["sid"], name, task["mark"], f"skipped: the same content as {twins[name]}")
            out.append(f"{task['sid']} {name}: the same content as {twins[name]}. Its pages show the pictures")
        else:
            failed += _one(raw, task, task["file"], None, out, None)
    for sid, s in raw.state.items():
        if s["file"] not in files and not s.get("gone"):
            out.append(f"{sid} {s['file']}: this file is not in 1-sources any more. Its raw content stays")
            s["gone"] = True
        elif s["file"] in files:
            s.pop("gone", None)
    return out, other, failed


def _again(raw, sid, mark, f, files):
    """Must this known file be read again?"""
    s = raw.state[sid]
    if s["fingerprint"] != mark or not raw.report.get(sid):
        return True
    needs = s.get("needs")
    if needs:                                                               # something was missing. Is it here now?
        return bool(package(needs)) if needs in ("pypdfium2", "openpyxl", "Pillow") else office.can(f.suffix.lower()) or bool(_twin(f, files))
    has = {x.split(" | ")[0] for x in raw.report[sid] if any(y.strip() in ("text ✔", "picture ✔", "photo ✔", "picture: later") for y in x.split("|"))}
    return bool(has - set(raw.read(sid)))


def _twin(f, files):
    """The name of the PDF next to it with the same name."""
    return next((n for n, p in files.items() if p.suffix.lower() == ".pdf" and p.stem.lower() == f.stem.lower() and p.parent == f.parent), None)


def _same_content(raw, name, got):
    """A PDF with the same name and the same words as a Word, PowerPoint or Excel file that was read before."""
    count = lambda text: collections.Counter(re.findall(r"\w{3,}", text.lower()))
    b = count(" ".join(p["title"] + " " + " ".join(p["lines"]) for p in got["pages"]))
    for sid, s in raw.state.items():
        stem, dot, suffix = s["file"].rpartition(".")
        if stem.lower() == name.rpartition(".")[0].lower() and suffix.lower() != "pdf" and raw.files(sid):
            a = count(" ".join(t + " " + "\n".join(x for x in body.split("\n") if not x.startswith(">")) for t, body, _ in raw.read(sid).values()))
            both = sum((a & b).values())
            if both > .75 * max(sum(a.values()), sum(b.values()), 1):
                return sid
    return None


def _skip(raw, sid, name, mark, why, needs=None):
    raw.state[sid] = {"file": name, "fingerprint": mark, **({"needs": needs} if needs else {}), "marks": {}}
    raw.store(sid, [])
    raw.report[sid] = [f"{sid} | {name} | {why}"]


def _one(raw, task, f, made, out, jobs):
    """Reads one file and stores it. With `jobs`, a file that needs an Office program can ask for it."""
    sid, name, suffix = task["sid"], task["name"], f.suffix.lower()
    try:
        if suffix in office.NEW and office.locked(f):
            raise sources.Unreadable("it has a password. Please send it without the password")
        if made is None and suffix in office.NEW:
            raise sources.Unreadable("PowerPoint, Word or Excel is missing", office.PROGRAM[suffix])
        if isinstance(made, str):
            if suffix in office.NEW:
                raise sources.Unreadable(f"{made}. Please save it as PDF", None if office.can(suffix) else office.PROGRAM[suffix])
            made = {}
        path = made.get(office.NEW[suffix]) if made and suffix in office.NEW else f
        if path is None:                                                    # the program made only the PDF
            path = made[".pdf"]
        got = sources.READ[path.suffix.lower()](path)
        needs, pdf = None, None
        if suffix == ".pdf" and (twin := _same_content(raw, name, got)):
            _skip(raw, sid, name, task["mark"], f"skipped: the same content as {twin}")
            out.append(f"{sid} {name}: the same content as {twin}, so it is not read again")
            return 0
        if path.suffix.lower() == ".pptx" and any(p.get("drawn") for p in got["pages"]) or path.suffix.lower() == ".docx" and got.get("shapes", 0) > 5:
            pdf = task["twin"] or (made or {}).get(".pdf")
            if pdf is None and jobs is not None and office.can(suffix):
                jobs.append((task, [".pdf"]))
                return 0
            got, pdf = _with_pdf(got, pdf, path.suffix.lower())
            if pdf is None and any(p["look"] for p in got["pages"]) or path.suffix.lower() == ".docx" and pdf is None:
                needs = office.PROGRAM[suffix]
    except sources.Unreadable as e:
        if e.needs in ("pypdfium2", "openpyxl", "Pillow"):
            out.append(f"{sid} {name}: {e}. Run `setup`")
            _skip(raw, sid, name, task["mark"], f"ask: {e}", e.needs)
        else:
            _skip(raw, sid, name, task["mark"], "ask: " + (f"this computer has no program for {suffix} files. Please save it as PDF" if e.needs else str(e)), e.needs)
            out.append(f"{sid} {name}: not read")
        return 1
    except Exception as e:                                                  # a file that breaks a reader must not stop the others
        _skip(raw, sid, name, task["mark"], "ask: this file cannot be read. Please save it as PDF")
        out.append(f"{sid} {name}: not read ({type(e).__name__}: {str(e)[:120]})")
        return 1
    if pdf is not None and pdf != task["twin"]:                             # the PDF that Office made
        raw.pictures.mkdir(parents=True, exist_ok=True)
        (raw.pictures / f"{sid}.pdf").write_bytes(Path(pdf).read_bytes())
    where = f"1-sources/{f.relative_to(raw.folder / '1-sources').as_posix()}" if got["unit"] == "page" and suffix == ".pdf" else \
        f"1-sources/{Path(pdf).relative_to(raw.folder / '1-sources').as_posix()}" if pdf is not None and pdf == task["twin"] else \
        f"2-raw-content/pictures/{sid}.pdf" if pdf is not None else None
    out += _store(raw, task, got, where, needs)
    return 0


def _with_pdf(got, pdf, kind):
    """The picture pages of a PowerPoint come from its PDF, with the tested rule. A Word file with drawn shapes is read as PDF."""
    if pdf is None:
        return got, None
    try:
        seen = sources.pdf(pdf)
    except sources.Unreadable:
        return got, None
    if kind == ".docx":
        return seen, pdf
    words = lambda pages: collections.Counter(re.findall(r"\w{3,}", " ".join(p["title"] + " " + " ".join(p["lines"]) for p in pages).lower()))
    a, b = words(got["pages"]), words(seen["pages"])
    slides = got["pages"]
    if len(seen["pages"]) != len(slides):                                   # some programs leave out hidden slides
        slides = [p for p in slides if not p.get("hidden")]
    if len(seen["pages"]) != len(slides) or a and sum((a & b).values()) < .5 * sum(a.values()):
        return got, None
    for p in got["pages"]:
        p["look"] = None
    for p, q in zip(slides, seen["pages"]):
        p["see"] = int(q["where"][1:])
        if q["look"] and p.get("drawn"):
            p["look"] = "scan" if not p["title"] and not p["lines"] else "picture"
    for p in got["pages"]:
        if "see" not in p and p.get("drawn"):
            p["lost"] = "not readable: the picture, because this slide is hidden and not in the PDF"
    return got, pdf


def _store(raw, task, got, pdf, needs):
    """Writes the raw files and the report of one source. Pages that did not change keep their text and notes."""
    sid, name = task["sid"], task["name"]
    before, old = raw.state.get(sid, {}), raw.read(sid)
    old_facts = {w: raw.facts(w) for w in old}
    free = collections.defaultdict(list)
    for w, m in before.get("marks", {}).items():
        if f"{sid}-{w}" in old or w == "" and sid in old:
            free[m].append(f"{sid}-{w}" if w else sid)
    text = " ".join([p["title"] + " " + " ".join(p["lines"]) for p in got["pages"]])
    lang = language(text)
    unsure = sources.words(text) < SURE
    guess, foreign = lang, None
    if lang not in (*LANGUAGES, "?"):
        lang, foreign = "?", None if unsure else lang
    if unsure:
        lang = "?"
    if before.get("fingerprint") == task["mark"] and before.get("language", "?") != "?":
        lang = before["language"]
    if got["unit"] == "" and got["pages"][0]["look"] == "photo" and before.get("language"):
        lang = before["language"]
    s = {"file": name, "fingerprint": task["mark"], "unit": "photo" if got["pages"][0]["look"] == "photo" else got["unit"], "language": lang,
         **({"pdf": pdf} if pdf else {}), **({"needs": needs} if needs else {}), **({"guess": guess} if guess != "?" and lang == "?" else {}), "marks": {}}
    raw.state[sid] = s
    for old_picture in raw.pictures.glob(f"{sid}-*") if raw.pictures.exists() else ():
        old_picture.unlink()
    if raw.pictures.exists():
        for x in [*raw.pictures.glob(f"look-{sid}*"), *([raw.pictures / f"{sid}.pdf"] if pdf != f"2-raw-content/pictures/{sid}.pdf" else [])]:
            x.unlink(missing_ok=True)
    pages, lines, moved, fresh, empty = [], [], [], [], []
    for p in got["pages"]:
        where = f"{sid}-{p['where']}" if p["where"] else sid
        facts, language_ = [], language(" ".join(p["lines"]), .15)
        if "skip" in p:
            facts = [f"not readable: {p['skip']}"]
        elif "same" in p:
            facts = [f"skipped: the same as {sid}-{p['same']}"]
        elif "more" in p:
            facts = [f"skipped: {sid}-{p['more']} has all of it, and more"]
        elif not (p["title"] or p["lines"] or p["look"]):
            facts = ["skipped: empty page" if got["unit"] in ("page", "slide", "part", "") else "skipped: empty sheet"]
        if facts:
            empty.append((where, facts[0]))
        else:
            s["marks"][p["where"]] = p["mark"]
            if "see" in p and p["see"] != int(p["where"][1:]):
                s.setdefault("see", {})[p["where"]] = p["see"]
            if free.get(p["mark"]):
                same = free[p["mark"]]
                was = same.pop(same.index(where)) if where in same else same.pop(0)
                title, body, _ = old[was]
                facts = [x for x in old_facts[was] if where != sid or not re.fullmatch(r"\d+ \w+|en|es|pt-BR|\?", x)]
                if was != where:
                    moved.append((was, where))
                known = "picture: later" in facts or any(x.startswith(("picture ✔", "photo ✔", "skipped: ", "not readable: ")) for x in facts)
                if p["look"] and not known:                                 # now there is a way to see it
                    facts, body = [*facts, "picture: later"], f"{body}\n\n{LATER}".strip("\n")
                elif not p["look"] and "picture: later" in facts:
                    facts.remove("picture: later")
                    body = body.replace(LATER, "").rstrip()
            else:
                fresh.append(where)
                title = p["title"] + (" (hidden slide)" if p.get("hidden") and got["unit"] == "slide" else " (hidden sheet)" if p.get("hidden") else "")
                body = "\n".join([*p["lines"], *(["", LATER] if p["look"] and p["lines"] else [LATER] if p["look"] else [])])
                facts = [*(["text ✔"] if p["title"] or p["lines"] else []), *(["picture: later"] if p["look"] else []), *([p["lost"]] if p.get("lost") else [])]
                if language_ in LANGUAGES and language_ != lang != "?" and sources.words(" ".join(p["lines"])) >= 2 * SURE:
                    facts.append(language_)
            pages.append((where, title.strip(), body))
            for n, (file_name, data) in enumerate(p["files"], 1):
                raw.pictures.mkdir(parents=True, exist_ok=True)
                (raw.pictures / f"{where}-{n}{Path(file_name).suffix.lower() or '.png'}").write_bytes(data)
        if where != sid:
            lines.append(" | ".join([where, *facts]))
        else:
            single = facts
    raw.store(sid, pages)
    raw.moved |= dict(moved)
    raw.fresh += fresh
    count = len(got["pages"])
    ask = ["ask: Save this file as PDF, too, and put it next to it. Then its pictures can be seen"] if needs else \
        [f"ask: This file is in {NAMES[foreign]}. The course can be in English, Spanish or Portuguese. Which one?"] if foreign else []
    ask += ["ask: A part inside this file is damaged, so something can be missing. Please send it again, or as PDF"] if got.get("lost") else []
    if got["unit"]:
        head = [sid, name, f"{count} {got['unit']}{'s' if count != 1 else ''}", lang, *ask]
    else:
        head = [sid, name, *single, *([lang] if s["unit"] != "photo" or lang != "?" else []), *ask]
    raw.report[sid] = [" | ".join(head)]
    if got["contents"]:
        raw.report[sid].append(f"# {sid} contents: " + " · ".join(got["contents"]))
    if got["removed"]:
        raw.report[sid].append(f"# {sid} without these lines, because they are on most pages: " + " · ".join(f'"{x[:80]}"' for x in got["removed"][:12]))
    raw.report[sid] += lines
    about = f"{sid} {name}: " + (f"{count} {got['unit']}{'s' if count != 1 else ''}" if got["unit"] else "photo" if s["unit"] == "photo" else "text")
    about += "" if s["unit"] == "photo" else f", {NAMES[lang]}" if lang != "?" else ", language not sure"
    out = [about]
    if before.get("marks") and old:
        out.append(f"    changed: {ranges([w.split('-', 1)[-1] for w in fresh]) or 'no page'}" + (f". Moved: {', '.join(a.split('-', 1)[-1] + ' is now ' + b.split('-', 1)[-1] for a, b in moved[:20])}{' …' if len(moved) > 20 else ''}" if moved else ""))
    why = collections.defaultdict(list)
    for where, x in empty:
        why["skipped: the next page has all of it" if "all of it" in x else "skipped: the same as another page" if "same as" in x else x].append(where.split("-", 1)[-1])
    out += [f"    {x}: {ranges(w)}" for x, w in why.items()]
    return out


def _course_language(raw):
    """One language in all files: the course gets it. Two languages: a question for the student."""
    path = raw.folder / "course.json"
    try:
        course = json.loads(path.read_text("utf-8-sig"))
    except (OSError, ValueError):
        return []
    size = collections.Counter()
    where = collections.defaultdict(list)
    for sid, s in raw.state.items():
        lang = s.get("language", "?")
        if lang in LANGUAGES:
            n = sum(sources.words(title + " " + body) for title, body, _ in raw.read(sid).values()) or 1
            size[lang] += n
            where[lang].append(sid)
    has = course.get("language") if course.get("language") in LANGUAGES else None
    lang = has or (next(iter(size)) if len(size) == 1 else None)
    for sid, s in raw.state.items():                                        # a short text: right when it fits the other files
        if lang and s.get("language") == "?" and s.get("unit") != "photo" and s.get("guess", lang) == lang:
            raw.new_language(sid, lang)
    if has:
        other = [x for x in size if x != has]
        return [f"The course is in {NAMES.get(has, has)}. {', '.join(where[x])} is in {NAMES[x]}" for x in other] if other else []
    if lang:
        course["language"] = lang
        write(path, json.dumps(course, ensure_ascii=False, indent=2) + "\n")
        return [f"Language of the course: {NAMES[lang]}. It is in course.json now"]
    if len(size) > 1:
        return ["Two languages: " + ", ".join(f"{NAMES[x]} ({', '.join(where[x])})" for x, _ in size.most_common())
                + '. Ask the student which one the course uses, then write it in course.json: "language"']
    return ['The language is not clear yet. Look at the files, or ask. Then write it in course.json: "language" (en, es or pt-BR)'] if raw.state else []


def _questions(raw):
    asks = []
    for sid in sorted(raw.report, key=natural):
        for line in raw.report[sid]:
            where, *facts = [x.strip() for x in line.split("|")]
            asks += [f"  {where}{' ' + facts[0] if where == sid and facts else ''}: {x[5:] if x.startswith('ask: ') else x}" for x in facts if x.startswith(("ask: ", "not readable: "))]
    return ["Ask the student:", *asks[:15], *([f"  … and {len(asks) - 15} more in report.md"] if len(asks) > 15 else [])] if asks else []


def later(raw):
    """Addresses that Claude has not seen yet: (without any text, with text)."""
    must, can = [], []
    for sid in sorted(raw.report, key=natural):
        for line in raw.report[sid]:
            where, *facts = [x.strip() for x in line.split("|")]
            if re.fullmatch(PAGE, where) and "picture: later" in facts:
                (can if "text ✔" in facts else must).append(where)
    return must, can


def _what(raw, where):
    """How this address can be seen, for pictures.make."""
    sid, _, rest = where.partition("-")
    s = raw.state.get(sid, {})
    if s.get("pdf"):
        n = s.get("see", {}).get(rest) or (int(rest[1:]) if re.fullmatch(r"p\d+", rest) else None)
        path = raw.folder / s["pdf"]
        return ("pdf", path, n) if n and path.exists() else None
    if s.get("unit") == "photo":
        path = raw.folder / "1-sources" / s["file"]
        return ("file", [path]) if path.exists() else None
    found = sorted((p for p in raw.pictures.glob(f"{where}-*") if re.fullmatch(re.escape(where) + r"-\d+\.\w+", p.name)), key=lambda p: natural(p.name)) if raw.pictures.exists() else []
    return ("file", found) if found else None


class _Collect:
    def __init__(self):
        self.problems = []

    def bad(self, n, text):
        self.problems.append(text)


def _look(raw, look, big, news):
    """Makes the next images for Claude, and says what to do with them."""
    must, can = later(raw)
    out, total = [], sum(len(s["marks"]) for s in raw.state.values())
    if news and total > 100:
        out.append(f"{total} pages in total. Ask the student which part comes first" + ("" if not any("contents:" in x for b in raw.report.values() for x in b) else ". The contents are in report.md"))
    if look:
        f, wanted = _Collect(), []
        for x in look.split(","):
            some = addresses(f, 0, x)
            wanted += some if " to " not in x else [w for w in some if w in must or w in can]
        if f.problems:
            return [*out, *f.problems]
        if not wanted:
            return [*out, "No page there has a picture that you have not seen."]
    else:
        wanted = must + (can if len(can) <= MANY else [])
        if len(can) > MANY:
            out.append(f"{len(can)} pages have pictures, too many for now. Write the syllabus from the text first. "
                       'Then look at the pages of one module: extract --look "S01-p1 to S01-p60"')
    if not wanted:
        if raw.pictures.exists():
            for old in raw.pictures.glob("look-*.jpg"):
                old.unlink()
        return out
    if not package("Pillow"):
        return [*out, f"{len(wanted)} pages need your eyes, but the package Pillow is missing. Run `setup`"]
    kinds = {**{w: "scan" for w in must}, **{w: "picture" for w in can}}
    ready = [(w, "photo" if raw.state.get(w.split("-")[0], {}).get("unit") == "photo" else kinds.get(w, "picture"), what)
             for w in wanted for what in [_what(raw, w)] if what]
    lost = [w for w in wanted if w not in {x[0] for x in ready}]
    images, rest, broken = pictures.make(ready, raw.pictures, big) if ready else ([], [], [])
    lost += broken
    if images:
        if not any((raw.folder / x).exists() for x in ("profile.json", "3-course/journey.md")):
            out.append("First open form 2 for the student, and wait for the answer (references/first-conversation.md). After it:")
        out.append(f"Look at {len(images)} image{'s' if len(images) > 1 else ''}, write what you see in 2-raw-content/{NOTES} and run `extract` again (references/extract.md):")
        out += [f"  {p.relative_to(raw.folder).as_posix()}" for p, _ in images]
    if rest:
        out.append(f"  {len(rest)} more pages come after these")
    if lost:
        out.append(f"Cannot be shown: {ranges(lost)}. The picture is damaged, the file is not in 1-sources any more, or it needs a PDF")
    return out
