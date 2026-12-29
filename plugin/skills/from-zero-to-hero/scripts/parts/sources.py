"""Reads the files of the student. One function per file type, all with the same result:

  unit      what one address is: page, slide, sheet, part, or "" for a file with one address (photo, short text)
  pages     [{"where": "p12", "title": "Interest", "lines": [...], "look": None, "mark": "...", "files": []}]
  removed   lines that were on most pages (footer, copyright, page number)
  contents  the bookmarks of a PDF

`look` says why Claude must see the page: "picture", "formula", "scan" (no text that a script can read) or
"photo". `files` are pictures from inside a Word or Excel file: [(name, bytes)]. A file that cannot be read
raises Unreadable, with a reason for the student.
"""
import collections
import csv
import hashlib
import io
import logging
import math
import re
import statistics
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
import zlib
from ctypes import byref, c_double, c_int, create_string_buffer
from datetime import date, datetime, time
from pathlib import Path, PurePosixPath

FULL, SMALL = 450, 120                                                      # words in one part of a long text: at most, at least
BULLET = "•●▪■◦○‣⁃∙·➢➤►▶✓✔❖◆◇★☐☑"
MATH = re.compile(r"math|cmmi|cmsy|cmex|cmbsy|mt ?extra|euclid|msam|msbm|stix|eufm", re.I)
MONO = re.compile(r"cour|consol|mono|menlo|typewriter|cmtt|lucidacons|inconsolata|fixedsys", re.I)
OLE = b"\xd0\xcf\x11\xe0"                                                   # an old Office file, or a new one with a password


class Unreadable(Exception):
    """The reason, in words for the student. `needs` names the program that would help."""

    def __init__(self, reason, needs=None):
        super().__init__(reason)
        self.needs = needs


def page(where, title="", lines=(), look=None, mark=None, files=()):
    lines = [safe(x) for x in lines]
    title = clean(title).replace("|", "/")[:160]
    return {"where": where, "title": title, "lines": lines, "look": look, "files": list(files),
            "mark": mark if mark is not None else fingerprint([title, lines, [hashlib.sha1(b).hexdigest() for _, b in files]])}


def fingerprint(what):
    return hashlib.sha1((what if isinstance(what, bytes) else repr(what).encode("utf-8", "replace"))).hexdigest()[:12]


def safe(line):
    """`## ` starts a page and `>` is what Claude saw. A line of the student gets a space before it."""
    return " " + line if line[:1] in ("#", ">") else line


LIGATURES = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl", 0xFB05: "st", 0xFB06: "st",
             0xA0: " ", 0x202F: " ", 0x2007: " ", 0xAD: None, 0x200B: None, 0x200C: None, 0x200D: None, 0xFEFF: None, 0xFFFE: None,
             **{i: None for i in range(32) if i not in (9, 10)}}


def whole(text):
    """Some files cut an emoji into two halves. Joins them again."""
    return text if text.isascii() or not re.search("[\ud800-\udfff]", text) else text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def clean(text):
    return re.sub(r"[ \t\n]+", " ", unicodedata.normalize("NFC", whole(text.translate(LIGATURES)))).strip()


def words(text):
    return len(re.findall(r"\w+", text))


ORDINAL = {"st", "nd", "rd", "th", "o", "a", "os", "as", "er", "ro", "ra", "do", "da", "to", "ta", "º", "ª", "TM", "SM", "®", "©"}


def raised(kind, text):
    """10³ -> 10^3, H₂O -> H_2O. Without the sign, 10³ would become 103."""
    inner = text.strip()
    if not inner or inner in ORDINAL:
        return text
    end = " " if text[-1:] == " " else ""
    return f"{kind}{inner}{end}" if re.fullmatch(r"\w+", inner) else f"{kind}({inner}){end}"


# PDF

class _Run:
    """Letters next to each other, with the same size and the same line."""
    __slots__ = ("text", "x0", "x1", "y", "size", "angle", "font", "gaps", "glued")

    def __init__(self, text, x0, x1, y, size, angle, font, glued):
        self.text, self.x0, self.x1, self.y, self.size, self.angle, self.font, self.gaps = text, x0, x1, y, size, angle, font, []
        self.glued = glued                                                  # the second half of a word: con-tinental


class _Line:
    __slots__ = ("runs", "x0", "x1", "y", "size", "angle", "text", "bullet", "mono", "gaps", "glued")

    def __init__(self, run):
        self.runs, self.x0, self.x1, self.y, self.size, self.angle = [run], run.x0, run.x1, run.y, run.size, run.angle
        self.bullet, self.glued = False, run.glued


MARKS = {"´": "\u0301", "ˊ": "\u0301", "`": "\u0300", "ˋ": "\u0300", "ˆ": "\u0302", "^": "\u0302", "˜": "\u0303", "~": "\u0303", "¨": "\u0308", "¸": "\u0327"}


def _accent(letter, mark):
    """a + ´ = á. Nothing, when there is no such letter."""
    new = unicodedata.normalize("NFC", {"ı": "i", "ȷ": "j"}.get(letter, letter) + MARKS[mark])
    return new if len(new) == 1 and letter.isalpha() else None


def _piece(a, b, size):
    """Two boxes with the same letter: is one of them only its accent? It is much lower, and stands right above or below the other one."""
    (left, foot, right, top), (l, f, r, t) = a, b
    low, high = sorted((top - foot, t - f))
    return low < .7 * high and min(right, r) - max(left, l) > .5 * min(right - left, r - l) and -.3 * low < max(foot - t, f - top) < .12 * size


def _runs(textpage, raw):
    h, n = textpage.raw, textpage.count_chars()
    text = textpage.get_text_range() if n else ""
    if len(text) != n:                                                      # rare: letters that the short way leaves out
        text = "".join(chr(raw.FPDFText_GetUnicode(h, i) or 32) for i in range(n))
    box, m, x, y, name, flags = raw.FS_RECTF(), raw.FS_MATRIX(), c_double(), c_double(), create_string_buffer(200), c_int()
    out, low, top, broken, moved = [], 0, 0, False, False
    marks, letters, waiting = any(a in text for a in MARKS), collections.deque(maxlen=160), {}
    accented = collections.deque(maxlen=8)                                  # the last letters with an accent, and their boxes
    for i, c in enumerate(text):
        if c in "\r\n":
            broken = True
            continue
        raw.FPDFText_GetLooseCharBox(h, i, byref(box))
        last = out[-1] if out else None
        if box.top - box.bottom < .01:                                      # a space that pdfium added between two words
            if last and not last.text.endswith(" "):
                last.text += " "
            continue
        if marks and c in MARKS:                                            # LaTeX prints an accent alone, somewhere in the same line. The place says which letter
            middle, foot, high = (box.left + box.right) / 2, box.bottom, .4 * (box.top - box.bottom)
            for run, at, left, right, bottom in reversed(letters):
                new = _accent(run.text[at], c) if left <= middle <= right and abs(foot - bottom) < high else None
                if new:
                    run.text = run.text[:at] + new + run.text[at + 1:]
                    break
            else:
                new = None
                for j in range(i + 1, min(i + 160, n)):
                    raw.FPDFText_GetLooseCharBox(h, j, byref(box))
                    if box.left <= middle <= box.right and abs(foot - box.bottom) < high and _accent(text[j], c):
                        new = waiting[j] = c
                        break
                raw.FPDFText_GetLooseCharBox(h, i, byref(box))
            if new:
                moved = True                                                # the way back to the letter looks like a space: "al ém"
                continue
        elif i in waiting:
            c = _accent(c, waiting[i])
        elif not c.isascii() and len(unicodedata.normalize("NFD", c)) > 1:   # Chrome prints the í of Cambria in two pieces, and says of both: this is í
            place = box.left, box.bottom, box.right, box.top
            if any(c == other and _piece(place, there, last.size) for other, there in accented):
                moved = True
                continue
            accented.append((c, place))
        if last and not last.angle and abs(box.bottom - low) < .05 and abs(box.top - top) < .05 and box.left > last.x1 - last.size:
            if not last.text.strip():                                       # spaces at the start of a line of code
                last.text, last.x0 = "", box.left
            elif moved and c != " " and box.left - last.x1 < .06 * last.size:
                last.text = last.text.rstrip()
            elif c != " " and box.left - last.x1 > .9 * last.size:          # a wide gap: maybe the columns of a table
                last.text = last.text.rstrip() + "\t"
                last.gaps.append((last.x1, box.left))
            moved = False
            last.text += c
            last.x1 = box.right if c != " " else last.x1
            if marks and c != " ":
                letters.append((last, len(last.text) - 1, box.left, box.right, box.bottom))
            continue
        raw.FPDFText_GetMatrix(h, i, byref(m))
        raw.FPDFText_GetCharOrigin(h, i, byref(x), byref(y))
        angle = 0 if abs(m.b) < .02 * (abs(m.a) + .001) and m.a > 0 else round(math.degrees(math.atan2(m.b, m.a)))
        size = raw.FPDFText_GetFontSize(h, i) * math.hypot(m.c, m.d) or 1
        if angle:                                                           # turned text: turn the place, too
            s, k = math.sin(math.radians(angle)), math.cos(math.radians(angle))
            u, v = x.value * k + y.value * s, y.value * k - x.value * s
            if last and last.angle == angle and abs(v - last.y) < .3 * size and u > last.x1 - size and not broken:
                last.text += c
                last.x1 = u + .5 * size
                continue
            place = (u, u + .5 * size, v)
        else:
            place, low, top = (box.left, box.right, y.value), box.bottom, box.top
        raw.FPDFText_GetFontInfo(h, i, name, 200, byref(flags))
        glued = bool(last and not broken and c.islower() and last.text[-1:].isalpha() and last.y - place[2] > .6 * size and place[0] < last.x0 + size)
        if last and last.text[-1:] in ("\x02", "\ufffe", "\xad"):            # the hyphen at the end of a line
            last.text, glued = last.text[:-1], c.islower()
        elif last and moved and not angle and not last.angle and abs(last.y - place[2]) < .3 * size and -.5 * size < place[0] - last.x1 < .06 * size:
            last.text = last.text.rstrip()
        out.append(_Run(c, *place, size, angle, name.value.decode("utf-8", "replace").split("+")[-1], glued))
        broken = moved = False
        if marks and not angle:
            letters.append((out[-1], 0, box.left, box.right, box.bottom))
    return [r for r in out if r.text.strip()]


def _lines(textpage, raw):
    """The lines of a page in reading order, with their place and size."""
    lines = []
    for r in _runs(textpage, raw):
        l = lines[-1] if lines else None
        if l and l.angle == r.angle and abs(r.y - l.y) < .5 * max(r.size, l.size) and r.x0 > l.x1 - .5 * l.size:
            l.runs.append(r)
            l.x1 = max(l.x1, r.x1)
            if r.size > 1.02 * l.size:
                l.size, l.y = r.size, r.y
        else:
            lines.append(_Line(r))
    for l in lines:
        first = l.runs[0]
        one = first.text.strip()
        other = len(l.runs) > 1 and l.runs[1].font != first.font and l.runs[1].x0 - first.x1 > .3 * l.size
        if len(one) == 1 and len(l.runs) > 1 and (one in BULLET or "\ue000" <= one <= "\uf8ff" or other):
            l.bullet, l.runs = True, l.runs[1:]                             # Wingdings and other bullets look like letters
        l.mono, l.x0 = bool(MONO.search(l.runs[0].font)), first.x0
        text, end, l.gaps = "", None, []
        for r in l.runs:
            up = r.y - l.y
            t = r.text
            if r.size < .93 * l.size and (up > .12 * l.size or up < -.06 * l.size):
                t = raised("^" if up > 0 else "_", t)
                text = text.rstrip() if end is not None and r.x0 - end < .3 * l.size else text
            elif end is not None and r.x0 - end > .9 * l.size and text.strip():
                text = text.rstrip() + "\t"
                l.gaps.append((end, r.x0))
            elif end is not None and r.x0 - end > .18 * l.size and not text.endswith(" "):
                text += " "
            text, end = text + t, r.x1
            l.gaps += r.gaps
        l.text = text
    for i, l in enumerate(lines):                                           # a gap is a column when it is very wide, or when a line near it has it, too
        near = [g for other in lines[max(0, i - 2):i] + lines[i + 1:i + 3] for g in other.gaps]
        for a, b in l.gaps:
            column = b - a > 2.5 * l.size or any(min(b, d) - max(a, c) > .3 * l.size for c, d in near)
            l.text = l.text.replace("\t", " | " if column and not l.mono else " ", 1)
    for l in lines:
        l.text = whole(l.text) if l.mono else _accents(clean(l.text))
        m = re.match(rf"(?:[{BULLET}\ue000-\uf8ff]|[-–—*](?= ))\s*(?:\| )?", l.text)
        if m and not l.mono and len(l.text) > m.end():
            l.bullet, l.text = True, l.text[m.end():]
        l.text = re.sub("[\ue000-\uf8ff]", "", l.text)
    return [l for l in lines if l.text.strip()]


ACCENTS = {"´": "\u0301", "ˆ": "\u0302", "˜": "\u0303", "¨": "\u0308", "¸": "\u0327"}


def _accents(text):
    """Some LaTeX files write `informac¸ ˜ao` or `informa¸c˜ao` for `informação`."""
    if not any(a in text for a in ACCENTS):
        return text
    text = re.sub(r"([cC]) ?¸ ?(?![cC])", lambda m: unicodedata.normalize("NFC", m[1] + ACCENTS["¸"]), text)
    return re.sub(rf"([{''.join(ACCENTS)}]) ?([A-Za-zı])",
                  lambda m: unicodedata.normalize("NFC", m[2].replace("ı", "i") + ACCENTS[m[1]]), text)


ENTRY = re.compile(r"[^\W\d][\w' ()-]{0,30}(:| [–=-]) \S")
CLITICS = {"se", "me", "te", "lhe", "lhes", "lo", "la", "los", "las", "nos", "vos", "o", "a", "os", "as"}         # diz-se, vê-lo


WORD = r"[^\W\d_]+(?:-[^\W\d_]+)*"


def _vocabulary(pages):
    """The words of the whole file. The two halves of a word that was cut at the end of a line are no words."""
    out = set()
    for p in pages:
        texts = [l.text.lower() for l in p["lines"]]
        for i in range(1, len(texts)):
            if p["lines"][i].glued or texts[i - 1].endswith("-"):
                texts[i - 1], texts[i] = re.sub(WORD + "-?$", "", texts[i - 1]), re.sub("^" + WORD, "", texts[i])
        out.update(w for t in texts for w in re.findall(WORD, t))
    return out


def _entries(a, b):
    """Two lines of a list of words, each with its meaning: they are not one sentence."""
    return bool(ENTRY.match(a) and ENTRY.match(b) and a[0].islower() == b[0].islower())


def _hyphen(text, after, known):
    """The hyphen at the end of a line: does it belong to the word (guarda-chuva, a link), or was the word only cut (con-tinental)?"""
    if re.search(r"(/|www\.)\S*$", text):
        return True
    left = re.search(r"(?:[^\W\d_]+-)+$", text)[0].lower()
    right = re.match(WORD, after)[0].lower()
    if left + right in known or left[:-1] + right in known:
        return left + right in known
    a, b = left.split("-")[-2], right.split("-")[0]
    return a + b not in known and (b in CLITICS or len(left.split("-")) > 2 or "-" in right or min(len(a), len(b)) > 3 and a in known and b in known)


def _join(lines, known):
    """Lines that belong together become one. `known` are the words of the whole file."""
    steps = [a.y - b.y for a, b in zip(lines, lines[1:]) if abs(a.size - b.size) < .05 * a.size and a.y - b.y > .5 * a.size]
    step = min(steps, default=0)
    out = []
    for l in lines:
        a = out[-1] if out else None
        if a and not l.bullet and not l.mono and not a.mono and abs(l.size - a.size) < .05 * a.size and l.angle == a.angle:
            down, text = a.low - l.y, a.text
            right = max(x.x1 for x in lines if abs(x.x0 - a.left) < 2 * a.size)
            small = l.text[:1].islower() and text[-1] not in ".:;!?"
            full = a.x1 > a.left + .88 * (right - a.left) and text[-1] not in ".:;!?" and not re.match(r"(\d{1,3}|\w)[.)] ", l.text)
            near = .3 * l.size < down <= (2.2 * l.size if small else max(1.15 * step, 1.25 * l.size)) and a.left - 4 * l.size < l.x0 < a.x1
            entries = not a.bullet and not l.glued and _entries(text, l.text)
            if (l.glued or small or full) and near and not entries and " | " not in text + l.text:
                if l.glued and text[-1:].isalpha():
                    text += "-"
                if re.search(r"[^\W\d_]-$", text) and l.text[:1].islower():
                    a.text = text + l.text if _hyphen(text, l.text, known) else text[:-1] + l.text
                else:
                    a.text = text + " " + l.text
                a.low, a.x1 = l.y, l.x1
                continue
        l_ = _Joined(l)
        out.append(l_)
    return out


class _Joined:
    def __init__(self, l):
        self.text, self.size, self.angle, self.bullet, self.mono, self.y = l.text, l.size, l.angle, l.bullet, l.mono, l.y
        self.low, self.left, self.x0, self.x1 = l.y, l.x0, l.x0, l.x1


def _title(lines, body, bottom, height):
    """The highest large line in the upper part, with the line below it when the title is long."""
    large = [i for i, l in enumerate(lines) if l.size >= 1.2 * body and not l.angle and l.y > bottom + .4 * height and not l.mono and words(l.text) and len(l.text) < 140]
    if not large:
        return "", lines
    i = max(large, key=lambda i: (round(lines[i].y), -i))
    l, n = lines[i], i + 1
    while n < len(lines) and n < i + 3 and abs(lines[n].size - l.size) < .03 * l.size and 0 < lines[n - 1].y - lines[n].y < 1.6 * l.size \
            and not lines[n].bullet and not l.bullet:
        n += 1
    return " ".join(x.text for x in lines[i:n]), lines[:i] + lines[n:]


def _text(lines, body, known):
    """Lines of a page -> lines of the raw file."""
    out, code = [], []
    levels = []
    for l in _join(lines, known):
        if l.bullet and not any(abs(l.x0 - x) < l.size for x in levels):
            levels = sorted([*levels, l.x0])

    def close():
        if code:
            edge = min(c.x0 for c in code)
            out.extend(["```", *(" " * round((c.x0 - edge) / (.6 * c.size)) + c.text.strip() for c in code), "```"])
            code.clear()

    for l in _join(lines, known):
        if l.mono:
            code.append(l)
            continue
        close()
        if l.bullet:
            level = next(i for i, x in enumerate(levels) if abs(l.x0 - x) < l.size)
            out.append("  " * min(level, 3) + "- " + l.text)
        else:
            out.append(f"**{l.text}**" if l.size >= 1.2 * body and len(l.text) < 100 and words(l.text) else l.text)
    close()
    return out


def _repeated(pages):
    """The same line at the same height on most pages, and the running title and page number in the upper or lower margin.
    In the middle of a page, lines with other numbers are content: "Step 1", "Step 2"."""
    def key(l, n):
        t = l.text.strip().lower()
        return ("number", int(t) - n) if re.fullmatch(r"\d{1,4}", t) else re.sub(r"\d+", "#", t)

    all_, margin = collections.defaultdict(dict), collections.defaultdict(set)
    for n, p in enumerate(pages):
        for l in p["lines"]:
            if len(l.text) < 150:
                all_[l.text.strip().lower()].setdefault(n, l.y)
                if not p["bottom"] + .09 * p["height"] < l.y < p["bottom"] + .91 * p["height"]:
                    margin[key(l, n)].add(n)
    most = max(5, .6 * len(pages))
    gone = {text for text, places in all_.items() if len(places) >= most
            and sum(abs(y - statistics.median(places.values())) < 3 for y in places.values()) >= most}
    removed = collections.OrderedDict()
    for n, p in enumerate(pages):
        keep = []
        for l in p["lines"]:
            k = key(l, n)
            outside = not p["bottom"] + .09 * p["height"] < l.y < p["bottom"] + .91 * p["height"]
            if len(l.text) < 150 and (l.text.strip().lower() in gone or outside and sum(abs(x - n) <= 4 for x in margin[k]) > 2):
                removed.setdefault(k, l.text if not isinstance(k, tuple) else "page numbers")
            else:
                keep.append(l)
        p["lines"] = keep
    return list(removed.values())


def pdf(path):
    try:
        import pypdfium2 as pdfium
        import pypdfium2.raw as raw
    except ImportError:
        raise Unreadable("the package pypdfium2 is missing", "pypdfium2") from None
    try:
        doc = pdfium.PdfDocument(path)
        count = len(doc)
    except pdfium.PdfiumError as e:
        raise Unreadable("it has a password. Please send it without the password" if "assword" in str(e)
                         else "the file is damaged, or it is not a real PDF. Please send it again") from None
    if not count:
        raise Unreadable("it has no page")
    pages, seen = [], collections.Counter()
    for n in range(count):
        try:
            p = _pdf_page(doc[n], raw)
        except (pdfium.PdfiumError, OSError, ValueError):                   # one damaged page is not the whole file
            p = {"lines": [], "pictures": [], "drawings": 0, "bottom": 0, "height": 1, "math": 0, "notes": [], "ink": 0, "broken": True}
        seen.update({same for same, _ in p["pictures"]})
        pages.append(p)
    usual = collections.Counter(p["drawings"] for p in pages).most_common(1)[0][0]     # lines of the page design
    logos = {same for same, times in seen.items() if times > max(3, .2 * count)}
    sizes = [l.size for p in pages for l in p["lines"] for _ in range(0, len(l.text), 10)]
    body = statistics.median(sizes) if sizes else 1
    if sum(len(l.text) for p in pages for l in p["lines"] if l.mono) > .5 * sum(len(l.text) for p in pages for l in p["lines"]):
        for p in pages:                                                     # everything is typed in one font: this is no code
            for l in p["lines"]:
                l.mono, l.text = False, clean(l.text)
    for p in pages:
        p["title"], p["lines"] = _title(p["lines"], body, p["bottom"], p["height"])
    removed = _repeated(pages)
    known = _vocabulary(pages)
    marks = {}
    contents = _contents(doc)
    for title, n in contents:
        if n <= count and not pages[n - 1]["title"]:
            pages[n - 1]["title"] = title
    out = []
    for n, p in enumerate(pages, 1):
        lines = _text(p["lines"], body, known) + [f"- (note) {x}" for x in p["notes"]]
        text = p["title"] + " ".join(lines)
        shown = [(same, size) for same, size in p["pictures"] if same not in logos]
        bad = sum(unicodedata.category(c) in ("Co", "Cn", "Cc") or c == "\ufffd" for c in text)
        look = "picture" if p["drawings"] > max(5, usual) or p["ink"] or sum(size for _, size in shown) > .02 else None
        if bad > .2 * len(text) > 0:                                        # letters without a meaning: a script cannot read this font
            lines, look, p["title"] = [], "scan", ""
        elif not text and (look or shown or p["drawings"]):
            look = "scan" if look else None
        elif not look and p["math"] > 4:
            look = "formula"
        mark = fingerprint([p["title"], lines, sorted(same for same, _ in shown), p["drawings"], p["ink"]])
        got = page(f"p{n}", p["title"], lines, look, mark)
        got["pictures"], got["drawings"] = {same for same, _ in shown}, p["drawings"]
        if p.get("broken"):
            got["skip"] = "damaged page"
        out.append(got)
    doc.close()
    _same(out)
    return {"unit": "page", "pages": out, "removed": removed, "contents": [f"p{n} {t}" for t, n in contents]}


def _pdf_page(g, raw):
    l0, b0, r0, t0 = g.get_bbox()
    pictures, drawings, math_, dots = [], 0, 0, []
    for o in g.get_objects(max_depth=6):
        if o.type == raw.FPDF_PAGEOBJ_IMAGE:
            l, b, r, t = o.get_bounds()
            size = max(0, min(r0, r) - max(l0, l)) * max(0, min(t0, t) - max(b0, b)) / ((r0 - l0) * (t0 - b0) or 1)
            n = raw.FPDFImageObj_GetImageDataRaw(o, None, 0)
            if 0 < n < 200_000:                                             # two large pictures never have the same length by chance
                data = create_string_buffer(n)
                raw.FPDFImageObj_GetImageDataRaw(o, data, n)
                n = zlib.crc32(data.raw)
            pictures.append(((round(l), round(b), round(r), round(t), n), size))
            if 0 < r - l < 14 and abs((r - l) - (t - b)) < 3:
                dots.append((l, b, r, t, 0))
        elif o.type in (raw.FPDF_PAGEOBJ_PATH, raw.FPDF_PAGEOBJ_SHADING):
            drawings += 1
            if drawings < 2000:
                l, b, r, t = o.get_bounds()
                if 0 < r - l < 14 and abs((r - l) - (t - b)) < .4 * (r - l):
                    dots.append((l, b, r, t, 1))
    lines = _lines(g.get_textpage(), raw)
    for l in lines if dots else ():                                         # a browser draws the bullets of a list
        dot = next((d for d in dots if not l.bullet and not l.angle and 0 < l.x0 - d[2] < 2.5 * l.size and .1 * l.size < d[3] - d[1] < .7 * l.size
                    and l.y - .05 * l.size < (d[1] + d[3]) / 2 < l.y + .75 * l.size), None)
        if dot:
            l.bullet, l.x0 = True, dot[0]
            drawings -= dot[4]
    for l in lines:
        math_ += sum(len(r.text.strip()) for r in l.runs if MATH.search(r.font))
    notes, ink = [], 0
    for i in range(raw.FPDFPage_GetAnnotCount(g)):                          # what the student wrote on the page
        a = raw.FPDFPage_GetAnnot(g, i)
        kind = raw.FPDFAnnot_GetSubtype(a)
        ink += kind in (raw.FPDF_ANNOT_INK, raw.FPDF_ANNOT_STAMP, raw.FPDF_ANNOT_LINE, raw.FPDF_ANNOT_SQUARE, raw.FPDF_ANNOT_CIRCLE,
                        raw.FPDF_ANNOT_POLYGON, raw.FPDF_ANNOT_POLYLINE)
        if kind in (raw.FPDF_ANNOT_TEXT, raw.FPDF_ANNOT_FREETEXT, raw.FPDF_ANNOT_HIGHLIGHT, raw.FPDF_ANNOT_UNDERLINE):
            size = raw.FPDFAnnot_GetStringValue(a, b"Contents", None, 0)
            if size > 2:
                buffer = create_string_buffer(size)
                raw.FPDFAnnot_GetStringValue(a, b"Contents", raw.cast(buffer, raw.POINTER(raw.FPDF_WCHAR)), size)
                notes.append(clean(buffer.raw[:size].decode("utf-16-le", "replace").rstrip("\0")))
        raw.FPDFPage_CloseAnnot(a)
    turn = collections.Counter(l.angle for l in lines for _ in l.text).most_common(1)
    if turn and turn[0][0]:                                                 # the whole page is turned
        a = math.radians(turn[0][0])
        edge = [y * math.cos(a) - x * math.sin(a) for x in (l0, r0) for y in (b0, t0)]
        b0, t0 = min(edge), max(edge)
        for l in lines:
            l.angle -= turn[0][0]
    return {"lines": lines, "pictures": pictures, "drawings": drawings, "bottom": b0, "height": t0 - b0 or 1, "math": math_,
            "notes": [x for x in notes if x], "ink": ink}


def _contents(doc):
    """The bookmarks: [(title, page)], two levels at most."""
    logging.getLogger("pypdfium2").setLevel(logging.ERROR)                  # it prints a line for every deeper level
    out = []
    try:
        for x in doc.get_toc(max_depth=2):
            dest = x.get_dest() if hasattr(x, "get_dest") else None
            n = dest.get_index() if dest else getattr(x, "page_index", None)
            title = clean((x.get_title() if hasattr(x, "get_title") else x.title) or "")
            if n is not None and title:
                out.append((title[:100], n + 1))
    except Exception:                                                       # damaged bookmarks are not worth a stop
        pass
    return out[:80]


def _same(pages):
    """Pages that are read once: the same page again, and slides that are built up step by step."""
    seen = {}
    for p in pages:
        if (p["title"] or p["lines"] or p["look"]) and "skip" not in p:
            first = seen.setdefault(p["mark"], p["where"])
            if first != p["where"]:
                p["same"] = first
    for a, b in zip(reversed(pages[:-1]), reversed(pages[1:])):
        if a["title"] == b["title"] and (a["lines"] or a["title"]) and "same" not in a and "skip" not in a and a["mark"] != b["mark"]:
            rest = iter(b["lines"])
            if all(x in rest for x in a["lines"]) and a.get("pictures", set()) <= b.get("pictures", set()) and a.get("drawings", 0) <= b.get("drawings", 0):
                a["more"] = b.get("more", b["where"])


# Word, PowerPoint and Excel: a zip file with XML

class Package:
    BIG = 300_000_000

    def __init__(self, path):
        with open(path, "rb") as f:
            start = f.read(4)
        if start == OLE:
            raise Unreadable("it has a password, or it is an old file with a new name. Please send it without the password")
        try:
            self.zip = zipfile.ZipFile(path)
            self.names, self.lost = set(self.zip.namelist()), []
        except (zipfile.BadZipFile, ValueError, OSError, NotImplementedError):
            raise Unreadable("the file is damaged. Please send it again") from None

    def read(self, part):
        info = self.zip.getinfo(part)
        if info.file_size > self.BIG:
            raise Unreadable("one part of the file is much too large")
        try:
            return self.zip.read(info)
        except (zlib.error, zipfile.BadZipFile, EOFError, OSError, RuntimeError, NotImplementedError) as e:
            raise ET.ParseError(f"damaged part: {part}") from e

    def xml(self, part, must=False):
        """A damaged part counts as an empty part, so the rest of the file is still read. With `must` it is an error."""
        try:
            return ET.fromstring(self.read(part))
        except (ET.ParseError, LookupError, ValueError) as e:               # LookupError: no such part, or a strange encoding
            if must:
                raise ET.ParseError(f"damaged part: {part}") from e
            self.lost.append(part)
            return ET.Element("damaged")

    def rels(self, part):
        """{id: (kind, part)} of one part of the package."""
        p = PurePosixPath(part)
        name = str(p.parent / "_rels" / (p.name + ".rels"))
        out = {}
        if name in self.names:
            for r in self.xml(name):
                target = r.get("Target", "")
                if r.get("TargetMode") != "External":
                    full = target[1:] if target.startswith("/") else _up(str(p.parent / target))
                    out[r.get("Id")] = (r.get("Type", "").rsplit("/", 1)[-1], full)
        return out


def _up(path):
    out = []
    for x in path.split("/"):
        if x == ".." and out:
            out.pop()
        elif x not in ("", ".", ".."):
            out.append(x)
    return "/".join(out)


def num(value, other=0):
    """A number from XML. In a damaged or strange file it can be anything."""
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return other


def deep(value):
    """The level of a list point: 0 to 8."""
    return min(8, max(0, num(value)))


def tag(x):
    return x.tag.rsplit("}", 1)[-1] if isinstance(x.tag, str) else ""


def attr(x, name):
    """An attribute without its long namespace."""
    return next((v for k, v in x.attrib.items() if k.rsplit("}", 1)[-1] == name), None)


def child(x, *names):
    for name in names:
        x = next((c for c in x if tag(c) == name), None) if x is not None else None
    return x


def opened(x):
    """The children. Of two versions of the same thing (AlternateContent) only the first."""
    for c in x:
        if tag(c) == "AlternateContent":
            choice = child(c, "Choice")
            yield from opened(choice if choice is not None and len(choice) else child(c, "Fallback") or [])
        else:
            yield c


def formula(x):
    """A formula of Word or PowerPoint as text: (a)/(b), x^2, √(…)"""
    kind = tag(x)
    inner = lambda name: "".join(formula(c) for c in (child(x, name) if child(x, name) is not None else []))
    group = lambda t: t if re.fullmatch(r"\w*|\w*\([^()]*\)", t) else f"({t})"
    if kind == "t":
        return x.text or ""
    if kind == "f":
        return f"{group(inner('num'))}/{group(inner('den'))}"
    if kind in ("sSup", "sSub", "sSubSup"):
        return group(inner("e")) + ("_" + group(inner("sub")) if "Sub" in kind else "") + ("^" + group(inner("sup")) if "Sup" in kind else "")
    if kind == "rad":
        return ("√" if not inner("deg") else f"root {inner('deg')} of ") + f"({inner('e')})"
    if kind == "nary":
        sign = child(x, "naryPr", "chr")
        sub, sup = inner("sub"), inner("sup")
        return (attr(sign, "val") if sign is not None else "∫") + (f"_{group(sub)}" if sub else "") + (f"^{group(sup)}" if sup else "") + " " + inner("e")
    if kind == "d":
        return "(" + ", ".join("".join(formula(c) for c in e) for e in x if tag(e) == "e") + ")"
    if kind == "m":
        return "[" + "; ".join(", ".join("".join(formula(c) for c in e) for e in r) for r in x if tag(r) == "mr") + "]"
    if kind.endswith("Pr"):
        return ""
    return "".join(formula(c) for c in x)


CHARTS = {"barChart": "bars", "bar3DChart": "bars", "lineChart": "line", "line3DChart": "line", "pieChart": "pie", "pie3DChart": "pie",
          "doughnutChart": "ring", "areaChart": "area", "area3DChart": "area", "scatterChart": "points", "bubbleChart": "bubbles", "radarChart": "radar"}


def chart(root):
    """A chart as text, with its numbers: Chart (bars) "Sales": Total: Jan 10, Feb 25"""
    text = lambda x: "".join(t.text or "" for t in x.iter() if tag(t) in ("t", "v")) if x is not None else ""
    plot = next((x for x in root.iter() if tag(x) == "plotArea"), None)
    if plot is None:
        return ""
    title = next((clean(text(c)) for c in root.iter() if tag(c) == "chart" for c in c if tag(c) == "title"), "")
    kinds, series = [], []
    axes = [clean(text(child(a, "title"))) for a in plot if tag(a).endswith("Ax") and child(a, "title") is not None]
    for x in plot:
        if tag(x) not in CHARTS:
            continue
        kinds.append(CHARTS[tag(x)])
        for s in x:
            if tag(s) != "ser":
                continue
            points = lambda *names: [clean(text(p)) for name in names for d in [child(s, name)] if d is not None for p in d.iter() if tag(p) == "pt"]
            names, values = points("cat", "xVal"), points("val", "yVal")
            pairs = [f"{a} = {_short(b)}" if a else _short(b) for a, b in zip(names or [""] * len(values), values)]
            more = f", and {len(pairs) - 30} more" if len(pairs) > 30 else ""
            name = clean(text(child(s, "tx")))
            series.append((name + ": " if name and name != title else "") + ", ".join(pairs[:30]) + more)
    if not series:
        return ""
    return f"Chart ({', '.join(dict.fromkeys(kinds))})" + (f' "{title}"' if title else "") + (f", axes {' and '.join(axes)}" if axes else "") + ": " + "; ".join(series)


def _short(value):
    """110.00000000000001 -> 110"""
    try:
        return f"{float(value):.10g}" if re.fullmatch(r"-?\d+(\.\d+)?(E[-+]?\d+)?", str(value), re.I) else str(value)
    except ValueError:
        return str(value)


def table(rows):
    """Rows of text -> a table in Markdown. One cell or one column is normal text."""
    rows = [[clean(c).replace("|", "/") for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    wide = max(len(r) for r in rows)
    if wide == 1:
        return [r[0] for r in rows]
    rows = [r + [""] * (wide - len(r)) for r in rows]
    return ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * wide, *("| " + " | ".join(r) + " |" for r in rows[1:])]


class _Numbers:
    """The numbers of a list. The file has only the kind of the list, not the numbers."""

    def __init__(self):
        self.at = {}

    def next(self, key, level, start=1):
        for k in [k for k in self.at if k[0] == key and k[1] > level]:
            del self.at[k]
        self.at[key, level] = self.at.get((key, level), start - 1) + 1
        return self.at[key, level]


# PowerPoint

def pptx(path):
    z = Package(path)
    try:
        main, rels = z.xml("ppt/presentation.xml", must=True), z.rels("ppt/presentation.xml")
    except ET.ParseError:
        raise Unreadable("the file is damaged, or it is not a real PowerPoint file. Please send it again") from None
    size = next((abs(num(x.get("cx")) * num(x.get("cy"))) for x in main if tag(x) == "sldSz"), 1) or 1
    slides = [rels[i][1] for x in main.iter() if tag(x) == "sldId" for i in [x.get(R_ID)] if i in rels]
    pages = []
    for n, part in enumerate(slides, 1):
        try:
            slide, own = z.xml(part, must=True), z.rels(part)
        except ET.ParseError:
            pages.append({**page(f"p{n}"), "skip": "damaged slide"})
            continue
        got = {"title": "", "lines": [], "area": 0, "shapes": 0, "media": [], "see": False}
        _shapes(z, own, child(slide, "cSld", "spTree"), got, size)
        for kind, target in own.values():
            if kind == "notesSlide" and target in z.names:
                note = {"title": "", "lines": [], "area": 0, "shapes": 0, "media": [], "see": False, "notes": True}
                _shapes(z, {}, child(z.xml(target), "cSld", "spTree"), note, size)
                if note["lines"]:
                    got["lines"] += ["Speaker notes:", *(x if x.startswith("-") else "- " + x for x in map(str.strip, note["lines"]))]
        look = "picture" if got["area"] > .02 or got["shapes"] > 5 or got["see"] else None
        if look and not got["title"] and not got["lines"]:
            look = "scan"
        p = page(f"p{n}", got["title"], got["lines"], look, fingerprint([got["title"], got["lines"], sorted(got["media"]), got["shapes"]]))
        p["pictures"], p["drawings"] = set(got["media"]), got["shapes"]
        p["drawn"] = bool(got["media"] or got["shapes"] or got["see"])
        if slide.get("show") == "0":
            p["hidden"] = True
        pages.append(p)
    if not pages:
        raise Unreadable("it has no slide")
    removed = _repeated_text(pages)
    _same(pages)
    return {"unit": "slide", "pages": pages, "removed": removed, "contents": [], "lost": z.lost}


R_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _shapes(z, rels, tree, got, size, scale=1.0):
    numbers = _Numbers()
    for x in opened(tree) if tree is not None else ():
        kind = tag(x)
        if kind == "grpSp":
            f = child(x, "grpSpPr", "xfrm")
            a, b = (child(f, "ext"), child(f, "chExt")) if f is not None else (None, None)
            a, b = (abs(num(e.get("cx")) * num(e.get("cy"))) if e is not None else 0 for e in (a, b))
            _shapes(z, rels, x, got, size, scale * (a / b if a and b else 1))
        elif kind == "sp":
            place = next((p for p in x.iter() if tag(p) == "ph"), None)
            what = place.get("type", "body") if place is not None else None
            if what in ("dt", "ftr", "sldNum", "hdr", "sldImg") or got.get("notes") and what != "body":
                continue
            lines = _paragraphs(child(x, "txBody"), what in ("body", "obj", "subTitle") and not got.get("notes"), numbers)
            if what in ("title", "ctrTitle") and not got["title"]:
                got["title"] = clean(" ".join(l.strip(" -") for l in lines))
            else:
                got["lines"] += lines
            got["shapes"] += what is None and child(x, "spPr") is not None and (not lines or child(x, "style") is not None or child(x, "spPr", "solidFill") is not None)
        elif kind == "cxnSp":
            got["shapes"] += 1
        elif kind == "pic":
            e = child(x, "spPr", "xfrm", "ext")
            got["area"] += abs(num(e.get("cx")) * num(e.get("cy"))) * scale / size if e is not None else .5
            for b in x.iter():
                if tag(b) == "blip" and attr(b, "embed") in rels:
                    got["media"].append(_crc(z, rels[attr(b, "embed")][1]))
                elif tag(b) in ("videoFile", "audioFile"):
                    got["lines"].append(f"({'video' if tag(b) == 'videoFile' else 'sound'}: a file like this cannot be read)")
        elif kind == "graphicFrame":
            for t in x.iter():
                if tag(t) == "tbl":
                    got["lines"] += table([[" / ".join(_paragraphs(child(c, "txBody"), False, _Numbers())) for c in r if tag(c) == "tc"] for r in t if tag(r) == "tr"])
                elif tag(t) in ("chart", "relIds", "oleObj"):
                    read = _data(z, rels, t, got["lines"])
                    got["see"] = got["see"] or tag(t) != "chart" or not read


def _crc(z, part):
    return z.zip.getinfo(part).CRC if part in z.names else part


def _data(z, rels, x, lines):
    """The numbers of a chart, or the words of a SmartArt."""
    where = rels.get(attr(x, "id") if tag(x) == "chart" else attr(x, "dm"), (0, ""))[1]
    if where not in z.names:
        return False
    root = z.xml(where)
    if tag(x) == "chart":
        text = chart(root)
    else:
        nodes = [clean("".join(t.text or "" for t in p.iter() if tag(t) == "t")) for p in root.iter() if tag(p) == "pt"]
        text = "Diagram: " + " · ".join(n for n in nodes if n) if any(nodes) else ""
    if text:
        lines.append("- " + text)
    return bool(text)


def _paragraphs(body, listed, numbers):
    """Text of a shape. In the main text field every paragraph is a point, if the slide does not say something else."""
    out = []
    for p in body if body is not None else ():
        if tag(p) != "p":
            continue
        text = ""
        for r in opened(p):
            if tag(r) == "r" or tag(r) == "fld" and not str(r.get("type")).startswith(("slidenum", "datetime")):
                up = child(r, "rPr")
                t, level = "".join(c.text or "" for c in r if tag(c) == "t"), num(up.get("baseline")) if up is not None else 0
                text = text + (raised("^" if level > 0 else "_", t) if level else t)
            elif tag(r) == "br":
                text += " "
            elif tag(r) in ("m", "oMath", "oMathPara"):
                text += formula(r)
        text = clean(text)
        about = child(p, "pPr")
        level = deep(about.get("lvl")) if about is not None else 0
        kinds = {tag(c) for c in about} if about is not None else set()
        if not text:
            continue
        if "buAutoNum" in kinds:
            out.append("  " * level + f"{numbers.next(id(body), level, num(child(about, 'buAutoNum').get('startAt'), 1))}. {text}")
        elif "buNone" not in kinds and (listed or kinds & {"buChar", "buBlip"}):
            out.append("  " * level + "- " + text)
        else:
            out.append(text)
    return out


def _repeated_text(pages):
    """The same line on most slides. Slide numbers and footers have their own fields, so they are not here."""
    count = collections.Counter(x for p in pages for x in set(p["lines"]) if len(x) < 150 and x != "Speaker notes:")
    gone = [x for x, n in count.items() if n >= max(5, .6 * len(pages))]
    for p in pages:
        p["lines"] = [x for x in p["lines"] if x not in gone]
    return [x.strip(" -") for x in gone]


# Word

def docx(path):
    z = Package(path)
    try:
        body, rels = child(z.xml("word/document.xml", must=True), "body"), z.rels("word/document.xml")
        styles, lists = _styles(z), _lists(z)
    except ET.ParseError:
        raise Unreadable("the file is damaged, or it is not a real Word file. Please send it again") from None
    notes = {}
    for part in ("word/footnotes.xml", "word/endnotes.xml"):
        if part in z.names:
            for f in z.xml(part):
                notes[part[5], attr(f, "id")] = clean(" ".join("".join(t.text or "" for t in p.iter() if tag(t) == "t") for p in f if tag(p) == "p"))
    d = {"z": z, "rels": rels, "styles": styles, "lists": lists, "numbers": _Numbers(), "notes": notes, "blocks": [], "shapes": 0,
         "times": collections.Counter()}
    _word(d, body if body is not None else [])
    for b in d["blocks"]:                                                   # a small or repeated picture is a logo
        b["files"] = [(name, data) for name, data, big in b.get("files", ()) if big and d["times"][name] < 4]
    parts = cut(d["blocks"])
    if not parts:
        raise Unreadable("it has no text and no picture")
    return {"unit": "part" if len(parts) > 1 else "", "pages": parts, "removed": [], "contents": [], "shapes": d["shapes"], "lost": z.lost}


def _styles(z):
    """{style: (level of the heading or 0, "toc", list)}"""
    out = {}
    if "word/styles.xml" in z.names:
        for s in z.xml("word/styles.xml"):
            if tag(s) == "style":
                name = (attr(child(s, "name"), "val") or "").lower() if child(s, "name") is not None else ""
                outline = child(s, "pPr", "outlineLvl")
                level = num(attr(outline, "val"), 9) + 1 if outline is not None else 0
                m = re.fullmatch(r"heading (\d)", name)
                based = attr(child(s, "basedOn"), "val") if child(s, "basedOn") is not None else None
                out[attr(s, "styleId")] = {"level": int(m[1]) if m else 1 if name == "title" else level if 0 < level < 10 else 0,
                                           "toc": name.startswith("toc "), "list": child(s, "pPr", "numPr"), "based": based}
    for s in out.values():
        b, n = s["based"], 0
        while b in out and n < 10 and not (s["level"] and s["list"] is not None):
            s["level"] = s["level"] or out[b]["level"]
            s["list"] = s["list"] if s["list"] is not None else out[b]["list"]
            b, n = out[b]["based"], n + 1
    return out


def _lists(z):
    """{(list, level): (kind, first number)}"""
    out, kinds = {}, {}
    if "word/numbering.xml" in z.names:
        root = z.xml("word/numbering.xml")
        for a in root:
            if tag(a) == "abstractNum":
                for l in a:
                    if tag(l) == "lvl":
                        start, form = child(l, "start"), child(l, "numFmt")
                        kinds[attr(a, "abstractNumId"), attr(l, "ilvl")] = (attr(form, "val") if form is not None else "bullet",
                                                                           num(attr(start, "val"), 1) if start is not None else 1)
        for n in root:
            if tag(n) == "num" and child(n, "abstractNumId") is not None:
                for (a, level), kind in kinds.items():
                    if a == attr(child(n, "abstractNumId"), "val"):
                        out[attr(n, "numId"), level] = kind
    return out


def _word(d, body):
    for x in opened(body):
        kind = tag(x)
        if kind == "p":
            _word_paragraph(d, x)
        elif kind == "tbl":
            rows = [[_cell(d, c) for c in opened(r) if tag(c) == "tc"] for r in opened(x) if tag(r) == "tr"]
            lines = table(rows)
            if lines:
                d["blocks"].append({"lines": lines, "level": 0})
        elif kind in ("sdt", "sdtContent", "ins", "customXml", "smartTag"):
            _word(d, x)


def _cell(d, cell):
    """The text of a cell. Pictures inside go to the page, too."""
    inner = {**d, "blocks": []}
    _word(inner, cell)
    d["shapes"] = max(d["shapes"], inner["shapes"])
    files = [f for b in inner["blocks"] for f in b.get("files", ())]
    if files:
        d["blocks"].append({"lines": [], "level": 0, "files": files})
    return " / ".join(l.strip() for b in inner["blocks"] for l in b["lines"])


def _word_paragraph(d, p):
    about = child(p, "pPr")
    style = child(about, "pStyle") if about is not None else None
    style = d["styles"].get(attr(style, "val"), {}) if style is not None else {}
    if style.get("toc"):
        return
    got = {"text": "", "files": [], "extra": [], "boxes": [], "bold": True}
    _word_runs(d, p, got)
    text = clean(got["text"])
    outline = child(about, "outlineLvl") if about is not None else None
    level = num(attr(outline, "val"), 9) + 1 if outline is not None else style.get("level", 0)
    level = level if 0 < level < 10 else 0
    points = child(about, "numPr") if about is not None else None
    points = points if points is not None else style.get("list")
    line = text
    if text and not level and points is not None and child(points, "numId") is not None and attr(child(points, "numId"), "val") != "0":
        at, level_ = attr(child(points, "numId"), "val"), attr(child(points, "ilvl"), "val") if child(points, "ilvl") is not None else "0"
        kind, first = d["lists"].get((at, level_), ("bullet", 1))
        line = "  " * deep(level_) + ("- " if kind in ("bullet", "none") else f"{d['numbers'].next(at, deep(level_), first)}. ") + text
    elif text and not level and got["bold"] and len(text) < 90 and text[-1] not in ".;,":
        level = 4                                                           # many students write a heading in bold, without a style
    if text or got["files"]:
        d["blocks"].append({"lines": [line] if text else [], "level": level if text else 0, "files": got["files"]})
    for extra in got["extra"]:
        d["blocks"].append({"lines": [extra], "level": 0})
    for box in got["boxes"]:
        _word(d, box)


SKIP = {"pPr", "rPr", "del", "moveFrom", "instrText", "delText", "fldData", "sectPr", "proofErr"}


def _word_runs(d, x, got):
    for c in opened(x):
        kind = tag(c)
        if kind in SKIP:
            continue
        if kind == "r":
            about, before = child(c, "rPr"), got["text"]
            _word_runs(d, c, got)
            new = got["text"][len(before):]
            up = attr(child(about, "vertAlign"), "val") if about is not None and child(about, "vertAlign") is not None else None
            if new.strip() and up in ("superscript", "subscript"):
                got["text"] = before + raised("^" if up == "superscript" else "_", new)
            bold = child(about, "b") if about is not None else None
            if new.strip() and (bold is None or attr(bold, "val") in ("0", "false")):
                got["bold"] = False
        elif kind == "t":
            got["text"] += c.text or ""
        elif kind in ("tab", "br", "cr"):
            got["text"] += " "
        elif kind == "noBreakHyphen":
            got["text"] += "-"
        elif kind in ("oMath", "oMathPara"):
            got["text"] += " " + formula(c) + " "
            got["bold"] = False
        elif kind in ("footnoteReference", "endnoteReference"):
            note = d["notes"].get((kind[0], attr(c, "id")))
            if note:
                got["extra"].append(f"(footnote to: {clean(got['text'])[-40:]}) {note}")
        elif kind in ("drawing", "pict", "object"):
            _word_drawing(d, c, got)
        else:
            _word_runs(d, c, got)


def _word_drawing(d, x, got):
    size = next((e for e in x.iter() if tag(e) == "extent"), None)
    big = size is None or abs(num(size.get("cx")) * num(size.get("cy"))) > (360_000 * 1.5) ** 2        # 1.5 cm x 1.5 cm
    for c in x.iter():
        kind = tag(c)
        if kind in ("blip", "imagedata"):
            part = d["rels"].get(attr(c, "embed") or attr(c, "id"), (0, ""))[1]
            if part in d["z"].names:
                d["times"][part] += 1
                try:
                    got["files"].append((part, d["z"].read(part), big))
                except ET.ParseError:
                    got["extra"].append("(a picture here is damaged)")
        elif kind in ("chart", "relIds"):
            _data(d["z"], d["rels"], c, got["extra"])
        elif kind == "txbxContent":
            got["boxes"].append(c)
        elif kind in ("wsp", "cxnSp", "shape", "line", "rect"):
            d["shapes"] += 1


def cut(blocks):
    """A long text in parts, at its headings. So every address is a place that the student can find."""
    pages, now, title, last, count, files, again = [], [], "", "", 0, [], 1

    def close():
        nonlocal now, title, count, files
        if now or files or title:
            pages.append((title, now, files))
        now, title, count, files = [], "", 0, []

    for b in blocks:
        lines, level = b["lines"], b["level"]
        n = sum(words(x) for x in lines)
        if level:
            if count >= SMALL or now and level <= 2 and count >= SMALL / 2:
                close()
            if not now and not title and not files:
                title = last = clean(lines[0])
                again = 1
            else:
                now.append(f"**{clean(lines[0])}**")
                last, again = clean(lines[0]), 1
            count += n
            files += b.get("files", [])
            continue
        pieces = [lines]
        if count + n > FULL:
            pieces = _pieces(lines) if n > FULL else [lines]
        for piece in pieces:
            m = sum(words(x) for x in piece)
            if count + m > FULL and count >= SMALL:
                close()
                again += 1
                title = f"{last} ({again})" if last else ""
            now += piece
            count += m
        files += b.get("files", [])
    close()
    pages = [p for p in pages if p[0] or p[1] or p[2]]
    out = []
    for i, (title, lines, files) in enumerate(pages, 1):
        look = "picture" if files else None
        if look and not words(title + " ".join(lines)):
            look = "scan"
        out.append(page(f"p{i}" if len(pages) > 1 else "", title, lines, look, files=files))
    return out


def _pieces(lines):
    """A very long paragraph, cut after a sentence."""
    out, now, count = [], [], 0
    for x in (s for line in lines for s in (re.split(r"(?<=[.!?]) +", line) if words(line) > 60 and not line.startswith("|") else [line])):
        now.append(x)
        count += words(x)
        if count > 150:
            out.append([" ".join(now)] if len(lines) == 1 else now)
            now, count = [], 0
    return out + ([[" ".join(now)] if len(lines) == 1 else now] if now else [])


# Text

def decode(data):
    """Finds the encoding: UTF-8, UTF-16, or the old one of Windows."""
    for mark, name in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe\0\0", "utf-32"), (b"\0\0\xfe\xff", "utf-32"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if data.startswith(mark):
            return data.decode(name, "replace")
    if data[1::2].count(0) > .4 * len(data[1::2]) > 0:
        return data.decode("utf-16-le", "replace")
    if data[::2].count(0) > .4 * len(data[::2]) > 0:
        return data.decode("utf-16-be", "replace")
    if len(data.translate(None, bytes(i for i in range(32) if i not in (9, 10, 12, 13, 27)))) < .98 * len(data):
        raise Unreadable("it is not a text file")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace") if data.count(b"\x81") + data.count(b"\x8d") == 0 else data.decode("latin-1")


HEADING = re.compile(r"(chapter|cap[ií]tulo|module|m[oó]dulo|unit|unidade?|lesson|lecci[oó]n|li[cç][aã]o|aula|tema|part|parte|section|secci[oó]n|se[cç][aã]o)\s+(\d+|[ivxlc]+)\b", re.I)


def _edge(lines):
    """Some text files have a line break at the same edge everywhere, for example after 72 letters. Finds that edge, or 0."""
    pairs = [(len(a), len(a) + 1 + len(b.split()[0])) for a, b in zip(lines, lines[1:]) if len(a) > 40 and b.strip()]
    edge = max((a for a, _ in pairs), default=0)
    return edge if edge <= 120 and sum(need > edge for _, need in pairs) > .6 * len(pairs) else 0


def text(path):
    raw = decode(Path(path).read_bytes()).replace("\r\n", "\n").replace("\r", "\n")
    lines = [unicodedata.normalize("NFC", l.translate({**LIGATURES, 9: "    "})).rstrip() for l in raw.split("\n")]
    md, blocks, para, fence = Path(path).suffix.lower() == ".md", [], [], None

    def close():
        if para:
            blocks.append({"lines": list(para), "level": 0})
            para.clear()

    wide = _edge(lines)
    for i, l in enumerate(lines):
        after = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if fence is not None:
            fence.append(l)
            if l.strip().startswith("```"):
                blocks.append({"lines": fence, "level": 0})
                fence = None
            continue
        bare = l.strip()
        m = re.match(r"(#{1,6})\s+(.+?)\s*#*$", l) if md else None
        if bare.startswith("```"):
            close()
            fence = [l]
        elif not bare:
            close()
        elif m:
            close()
            blocks.append({"lines": [m[2]], "level": len(m[1])})
        elif re.fullmatch(r"(={3,}|-{3,})", after) and len(bare) < 90 and not para and not bare.startswith(("-", "|")):
            close()
            blocks.append({"lines": [bare], "level": 1 if after[0] == "=" else 2})
        elif re.fullmatch(r"={3,}|-{3,}", bare):
            continue
        elif not para and len(bare) < 90 and not bare.startswith(("-", "*", "|")) and bare[-1] not in ".,;" \
                and (HEADING.match(bare) or bare.isupper() and len(re.findall(r"[^\W\d_]", bare)) > 3):
            blocks.append({"lines": [bare], "level": 1 if HEADING.match(bare) else 2})
        elif para and lines[i - 1].strip() and len(lines[i - 1]) > 40 and len(lines[i - 1]) + 1 + len(bare.split()[0]) > wide >= len(lines[i - 1]) \
                and not re.match(r"([-*+•|]|\d+[.)]) ", bare) and not para[-1].startswith("|"):
            para[-1] += " " + bare                                          # broken at the edge: the next word did not fit
        else:
            para.append(l)
    close()
    if fence:
        blocks.append({"lines": fence, "level": 0})
    parts = cut(blocks)
    if not parts:
        raise Unreadable("the file is empty")
    return {"unit": "part" if len(parts) > 1 else "", "pages": parts, "removed": [], "contents": []}


# Tables

def csv_(path):
    raw = decode(Path(path).read_bytes())
    if not raw.strip():
        raise Unreadable("the file is empty")
    sample = "\n".join(raw.splitlines()[:20])
    mark = max(",;\t|", key=lambda c: (min((l.count(c) for l in sample.splitlines() if l.strip()), default=0), sample.count(c)))
    rows = [[clean(c) for c in r] for r in csv.reader(io.StringIO(raw, newline=""), delimiter=mark)]
    comma = mark == ";" and re.search(r"\d,\d", raw) is not None
    cells = [[(_number(c, comma), "", "") for c in r] for r in rows]
    return {"unit": "", "pages": [page("", "", _blocks(cells))], "removed": [], "contents": []}


def _number(text, comma):
    t = text.replace(".", "").replace(",", ".") if comma else text.replace(",", "")
    if re.fullmatch(r"-?\d+(\.\d+)?", t) and not re.match(r"0\d", t):       # 007 is a name, not a number
        return float(t) if "." in t else int(t)
    return text


ROWS, COLUMNS, DEEP = 30, 20, 5000                                          # shown completely, columns, rows with formulas


def xlsx(path):
    try:
        import openpyxl
    except ImportError:
        raise Unreadable("the package openpyxl is missing", "openpyxl") from None
    z = Package(path)                                                       # finds damaged files and passwords first
    try:
        data = Path(path).read_bytes()                                      # openpyxl keeps a damaged file open
        values, formulas = (openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=x) for x in (True, False))
    except Exception:                                                       # openpyxl has many kinds of errors
        raise Unreadable("the file is damaged, or it is not a real Excel file. Please send it again") from None
    drawn, pages, used = _sheet_drawings(z), [], set()
    for sheet in values.worksheets:
        name = re.sub(r"[\s|,·<>\"/\\:*?]+", "-", sheet.title).strip("-") or "sheet"
        where, n = "sheet-" + name, 2
        while where in used:
            where, n = f"sheet-{name}-{n}", n + 1
        used.add(where)
        rows, limit = [], 0
        try:
            for a, b in _both(sheet, formulas[sheet.title]):
                rows.append([(x.value, y.value if y is not None and isinstance(y.value, str) and y.value.startswith("=") else
                              "=" + str(getattr(y.value, "text", "") or "").lstrip("=") if y is not None and hasattr(y.value, "text") else "",
                              x.number_format if x.value is not None else "") for x, y in zip(a, b)])
                if len(rows) >= 100_000:
                    limit = len(rows)
                    break
        except Exception:
            pages.append({**page(where, sheet.title), "skip": "damaged sheet"})
            continue
        charts, files = drawn.get(sheet.title, ([], []))
        lines = _blocks(rows) + ["- " + c for c in charts]
        if limit:
            lines.append(f"- Only the first {limit} rows were read")
        look = "picture" if files and lines else "scan" if files else None
        p = page(where, sheet.title, lines, look, files=files)
        if sheet.sheet_state != "visible":
            p["hidden"] = True
        pages.append(p)
    values.close()
    formulas.close()
    if not pages:
        raise Unreadable("it has no sheet with cells")
    return {"unit": "sheet", "pages": pages, "removed": [], "contents": [], "lost": z.lost}


def _both(sheet, twin):
    """The same row twice: with the values and with the formulas."""
    for s in (sheet, twin):
        s.reset_dimensions()
    second = twin.iter_rows()
    for n, a in enumerate(sheet.iter_rows()):
        b = next(second, ()) if n < DEEP else ()
        yield a, list(b) + [None] * (len(a) - len(b))


def _sheet_drawings(z):
    """{sheet: ([charts as text], [(name, picture)])}"""
    out, rels = {}, z.rels("xl/workbook.xml")
    for s in z.xml("xl/workbook.xml").iter():
        if tag(s) != "sheet" or s.get(R_ID) not in rels:
            continue
        charts, files = [], []
        for kind, part in z.rels(rels[s.get(R_ID)][1]).values():
            if kind != "drawing" or part not in z.names:
                continue
            own = z.rels(part)
            for x in z.xml(part).iter():
                if tag(x) == "chart" and attr(x, "id") in own:
                    lines = []
                    _data(z, own, x, lines)
                    charts += [l[2:] for l in lines]
                elif tag(x) == "blip" and own.get(attr(x, "embed"), (0, ""))[1] in z.names:
                    name = own[attr(x, "embed")][1]
                    try:
                        files.append((name, z.read(name)))
                    except ET.ParseError:
                        z.lost.append(name)
        out[s.get("name")] = charts, files
    return out


def show(value, form=""):
    """A value as the student sees it: 0.1 with a percent format is 10%."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == time() else value.isoformat(" ", "minutes")
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, (int, float)):
        if "%" in form:
            return f"{value * 100:.6g}%"
        places = re.search(r"0\.(0+)", form)
        return str(value) if isinstance(value, int) else f"{round(value, len(places[1])) if places else value:.10g}"
    return clean(str(value))


def _blocks(rows):
    """Cells -> text."""
    cells = [{c: x for c, x in enumerate(row, 1) if show(x[0]) or x[1]} for row in rows]
    names, shapes = {}, [_shape(some, first) for first, some in _areas(cells, 1)]
    for s in shapes:                                                        # first all names, because a formula can use any table
        names.update(s["names"])
    return [line for s in shapes for line in _tell(s, names)]


def _areas(rows, first):
    """(first row, rows) of every table on a sheet. Empty rows and empty columns are the borders."""
    block, start = [], first
    for n, cells in enumerate([*rows, {}], first):
        if cells:
            start = start if block else n
            block.append(cells)
        elif block:
            columns = sorted({c for r in block for c in r})
            cuts = [i for i in range(1, len(columns)) if len(block) > 1 and len(columns) > 2 and columns[i] - columns[i - 1] > 1]
            if not cuts:
                yield start, block
            for i, j in zip([0, *cuts], [*cuts, len(columns)]) if cuts else ():
                some = set(columns[i:j])
                yield from _areas([{c: x for c, x in r.items() if c in some} for r in block], start)
            block = []


def _letter(c):
    out = ""
    while c:
        c, r = divmod(c - 1, 26)
        out = chr(65 + r) + out
    return out


def _is_text(cell):
    return cell is not None and isinstance(cell[0], str) and not cell[1]


def _shape(rows, first):
    """What kind of table is this? `names` = {(row, column): name of the cell}, for the formulas."""
    above, names = [], {}
    while len(rows) > 1 and len(rows[0]) == 1 and _is_text(next(iter(rows[0].values()))) and len({c for r in rows[1:] for c in r}) > 1:
        above.append(show(next(iter(rows[0].values()))[0]))                 # a title above the table
        rows, first = rows[1:], first + 1
    columns = sorted({c for r in rows for c in r})
    head = len(rows) > 1 and len(rows[0]) > 1 and all(map(_is_text, rows[0].values())) and len(rows[0]) >= .6 * len(columns)
    if len(columns) <= 2 and all(_is_text(r.get(columns[0])) for r in rows) and not (head and any(not _is_text(r.get(columns[1])) for r in rows[2:])):
        for n, r in enumerate(rows, first):                                 # a name and its value
            if len(columns) > 1 and columns[1] in r:
                names[n, columns[1]] = show(r[columns[0]][0])
        return {"kind": "list", "above": above, "rows": rows, "first": first, "columns": columns, "names": names}
    data = rows[1:] if head else rows
    start = first + (1 if head else 0)
    title = {c: show(rows[0][c][0]) if head and c in rows[0] else f"column {_letter(c)}" for c in columns}
    names = {(n, c): title[c] for n in range(start, start + min(len(data), DEEP)) for c in columns}
    return {"kind": "table", "above": above, "rows": data, "first": start, "columns": columns, "title": title, "names": names}


def _tell(s, names):
    out, rows, columns = list(s["above"]), s["rows"], s["columns"]
    if s["kind"] == "list":
        for n, r in enumerate(rows, s["first"]):
            label, value = show(r[columns[0]][0]), r.get(columns[1]) if len(columns) > 1 else None
            math_ = f" (= {_say(value[1], n, columns[1], names, {})})" if value and value[1] else ""
            out.append(f"- {label}: {_value(value)}{math_}" if value else f"- {label}" if len(rows) > 1 else label)
        return out
    title, shown = s["title"], columns[:COLUMNS]
    some = rows if len(rows) <= ROWS else rows[:10]
    out += table([[title[c] for c in shown], *([_value(r.get(c)) for c in shown] for r in some)])
    if len(columns) > COLUMNS:
        out.append(f"- {len(columns) - COLUMNS} more columns: {', '.join(title[c] for c in columns[COLUMNS:COLUMNS + 40])}")
    if len(some) < len(rows):
        out.append(f"- {len(rows) - len(some)} more rows, {len(rows)} in total")
        for c in columns:
            v = [r[c][0] for r in rows if c in r and type(r[c][0]) in (int, float)]
            form = next((r[c][2] for r in rows if c in r), "")
            if len(v) > .8 * len(rows):
                out.append(f"- {title[c]}: from {show(min(v), form)} to {show(max(v), form)}, sum {show(sum(v), form)}")
    return out + _formulas(rows, s["first"], columns, title, names)


def _vf(cell):
    return cell[0], cell[2]


def _value(cell):
    if not cell:
        return ""
    return show(*_vf(cell)) or ("(not calculated)" if cell[1] else "")


def _formulas(data, start, columns, title, names):
    """What the formulas of a table do: Interest = Start * 10%"""
    out = []
    for c in columns:
        found = {}
        for n, r in enumerate(data[:DEEP], start):
            if c in r and r[c][1]:
                found.setdefault(_say(r[c][1], n, c, names, title), []).append(n)
        for text_, at in list(found.items())[:4]:
            all_ = len(at) == len(data)
            place = "" if all_ else f" (row {at[0]})" if len(at) == 1 else f" (rows {at[0]} to {at[-1]})"
            out.append(f"- Formula: {title[c]}{place} = {text_}")
        if len(found) > 4:
            out.append(f"- {len(found) - 4} more formulas in {title[c]}")
    return out[:25]


REF = re.compile(r"('[^']+'!|\b\w+!)?\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?(?![\w(])")


ALL = re.compile(r"(?<![\w!'$:])\$?([A-Z]{1,3}):\$?([A-Z]{1,3})(?![\w(:])")


def _say(formula_, row, column, names, title):
    """=B2*10% in row 2 -> Start * 10%"""
    def one(m):
        sheet, col, n, col2, n2 = m.groups()
        if sheet:
            return m[0].replace("$", "")
        c, n = _column(col), int(n)
        name = names.get((n, c))
        if col2:
            if not name or col != col2 or names.get((int(n2), c)) != name:
                return m[0].replace("$", "")
            after = int(n2) + 1
            whole_ = names.get((n - 1, c)) != name and (after == row or names.get((after, c)) != name)
            return name if whole_ else f"{name} (rows {n} to {n2})"
        if not name:
            return m[0].replace("$", "")
        if name != title.get(c) or n == row:                                # a named value, or the same row
            return name
        away = n - row
        return f"{name} ({abs(away)} row{'s' if abs(away) > 1 else ''} {'above' if away < 0 else 'below'})" if abs(away) < 3 else f"{name} (row {n})"

    def all_of(m):                                                          # SUM(F:F)
        found = {v for (_, c), v in names.items() if c == _column(m[1])}
        return found.pop() if m[1] == m[2] and len(found) == 1 else m[0]

    parts = re.split(r'("[^"]*")', formula_.lstrip("=").replace("_xlfn.", "").replace("_xlws.", ""))
    text_ = "".join(p if p.startswith('"') else REF.sub(one, ALL.sub(all_of, p)) for p in parts)
    return re.sub(r"\s+", " ", re.sub(r"(?<=[\w)%])([*/+])(?=[\w(])", r" \1 ", text_)).strip()[:200]


def _column(letters):
    n = 0
    for c in letters:
        n = 26 * n + ord(c) - 64
    return n


# Photos

def photo(path):
    try:
        from PIL import Image, ImageOps, UnidentifiedImageError
    except ImportError:
        raise Unreadable("the package Pillow is missing", "Pillow") from None
    try:
        with Image.open(path) as im:
            im.draft("RGB", (64, 64))
            ImageOps.exif_transpose(im).convert("RGB").resize((8, 8))       # reads the whole file, so damage shows now
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise Unreadable("the photo is damaged, or it is not a real photo. Please send it again") from None
    return {"unit": "", "pages": [page("", "", [], "photo", fingerprint(Path(path).read_bytes()))], "removed": [], "contents": []}


READ = {".txt": text, ".md": text, ".csv": csv_, ".pdf": pdf, ".pptx": pptx, ".docx": docx, ".xlsx": xlsx,
        ".jpg": photo, ".jpeg": photo, ".png": photo}
