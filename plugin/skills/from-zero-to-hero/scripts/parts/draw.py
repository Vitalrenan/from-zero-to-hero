"""Draws the diagrams of a course: one short line of text goes in, HTML or SVG comes out.

All diagrams use the classes of assets/style.css, so they look the same in every course. Texts are
real HTML text: they wrap, they can be copied, and they stay large on a phone.
"""
import re
import unicodedata
from html import escape
from math import atan2, cos, degrees, floor, log10, pi, sin


def rich(text):
    """**bold** -> <b>bold</b>. Everything else is plain text."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))


def number(text, big):
    """'1,331.50' if the sign between thousands is "," and '1.331,50' if it is ".". None: not written like that."""
    small = "." if big == "," else ","
    if len(text) < 20 and re.fullmatch(rf"([1-9]\d{{0,2}}(\{big}\d{{3}})+|\d+)(\{small}\d+)?", text):
        return float(text.replace(big, "").replace(small, "."))


def style(texts, lang):
    """The sign between thousands: English 1,331.50, Portuguese 1.331,50. Spanish: as in the files of the student."""
    signs = {"en": ",", "pt-BR": "."}.get(lang, ".,")
    fits = [big for big in signs if all(number(x, big) is not None for x in texts)]
    if not fits:
        wrong = next((x for x in texts if number(x, signs[0]) is None), "")
        raise ValueError(f"`{wrong}` is not written like the other numbers of this course: {'1,331.50' if signs == ',' else '1.331,50'}.")
    return max(fits, key=lambda big: sum(x.count(big) for x in texts))


def marked(part):
    """`* text` = the important part of a diagram. `**text**` is only bold."""
    return (" key", part[1:].strip()) if re.match(r"\*(?!\*(?!\*))", part) else ("", part)


def _timeline(parts, lang):
    rows = []
    for part in parts:
        key, part = marked(part)
        when, two, what = part.partition("::")
        if not two or not when.strip() or not what.strip():
            raise ValueError(f"`{part}` needs a time and a text, like `1820 :: Revolution`.")
        rows.append(f'<li class="when{key}"><b>{escape(when.strip())}</b><span>{rich(what.strip())}</span></li>')
    return f'<ol class="timeline">{"".join(rows)}</ol>'


VALUE = r"[\d.,]*\d"
MONEY = r"(?:[A-Z]{0,3}[$€£¥]) ?"


def bar(part):
    """'year 1 1,000 + 100' -> ('year 1', ['1,000', '100'], '', ''). The last two: what stands before and after the number, like € or %"""
    m = re.fullmatch(rf"(.*?)\s+({MONEY})?({VALUE}(?:\s*\+\s*{VALUE})?)(\s?[^\s\d.,+]{{1,8}})?", part)
    if not m:
        raise ValueError(f"`{part}` needs a name and a number, like `year 1 1,100`, `year 1 1,000 + 100` or `coffee 15%`.")
    return m[1], [x.strip() for x in m[3].split("+")], m[2] or "", m[4] or ""


def written(value, big, digits=0):
    text = f"{value:,.{digits}f}"
    return text if big == "," else text.translate({44: ".", 46: ","})


def _bars(parts, lang):
    rows = [(key, *bar(part)) for key, part in map(marked, parts)]
    if len(units := {row[3:] for row in rows}) > 1:
        raise ValueError(f"the bars have different units: {', '.join(sorted(''.join(u).strip() or 'no unit' for u in units))}. One drawing has one unit.")
    before, after = map(escape, rows[0][3:])
    big = style([x for row in rows for x in row[2]], lang)
    small = "." if big == "," else ","
    digits = max(len(x.partition(small)[2]) for row in rows for x in row[2])
    bars = [(key, name, [number(x, big) for x in texts], texts) for key, name, texts, *_ in rows]
    top = max(sum(values) for _, _, values, _ in bars) or 1
    out, thin = [], ""
    for key, name, values, texts in bars:
        grown = ""
        if len(values) > 1:
            more, part = f"<em>+{escape(texts[1])}</em>", f'<i class="grown" style="--part:{values[1] / top:.4f}">'
            if values[1] < .08 * top:                                        # too thin for its number: it stands above the part
                thin, grown = " thin", f"{more}{part}</i>"
            else:
                grown = f"{part}{more}</i>"
        out.append(f'<li class="bar{key}"><b>{before}{written(sum(values), big, digits)}{after}</b>{grown}<i style="--part:{values[0] / top:.4f}"></i>'
                   f'<span>{escape(name)}</span></li>')
    two = " two" if any(wide(name, 17) > 74 for _, name, *_ in bars) else ""   # a long name needs a second line
    return f'<ol class="bars{two}{thin}">{"".join(out)}</ol>'


def chain(part):
    """`A > (how) * B x> (why not) C` -> [("", "A", "", False), (" key", "B", "how", False), ("", "C", "why not", True)]"""
    pieces, out = re.split(r"(?:(?<=\s)(x))?>", part), []
    for i in range(0, len(pieces), 2):
        key, text = marked(pieces[i].strip())
        by = re.match(r"\((.+?)\)\s*(.*)$", text) if i else None
        if by:
            key, text = marked(by[2]) if not key else (key, by[2])
        if not text:
            raise ValueError("has an empty box. It looks like `Start > Interest > New start`.")
        out.append((key, text, by[1] if by else "", bool(i and pieces[i - 1])))
    return out


def _boxes(parts, lang):
    """`Start > Interest > New start`, with a word on an arrow: `Bank > (lends) Shop`, and a way that is closed: `Shop x> (no money) Bank`"""
    out = []
    for part in parts:
        row = []
        for key, text, by, shut in chain(part):
            if shut and not by:
                raise ValueError(f"the closed way before `{text}` needs its reason: `x> (the reason) {text}`.")
            if by:
                row.append(f'<li class="to{" shut" if shut else ""}">{rich(by)}</li>')
            row.append(f'<li class="box{key}">{rich(text)}</li>')
        out.append(f'<ol class="boxes">{"".join(row)}</ol>')
    return "".join(out)


def _cycle(parts, lang):
    """`Evaporation > Clouds > Rain > Sea`: the last one leads to the first one again."""
    row = chain(parts[0])
    if len(parts) > 1 or not 3 <= len(row) <= 6:
        raise ValueError("a cycle is one line with 3 to 6 stations: `cycle | Sea > Clouds > Rain`. The last one leads to the first one by itself.")
    if any(by or shut for _, _, by, shut in row):
        raise ValueError("the arrows of a cycle have no text. Write it into the bullets.")
    n, wide = len(row), 125                                                 # a frame of 125 x 100
    if n < 5:                                                               # a ring
        a, b = 46, 38
        on = lambda i: (wide / 2 + a * sin(2 * pi * i / n), 50 - b * cos(2 * pi * i / n))
        places, way = [on(i) for i in range(n)], f'<ellipse cx="{wide / 2}" cy="50" rx="{a}" ry="{b}"/>'
        turn = lambda i: degrees(atan2(b * sin(2 * pi * i / n), a * cos(2 * pi * i / n)))
        heads = [(*on(i + .5), turn(i + .5)) for i in range(n)]
    else:                                                                   # long names need more room: two columns, like a race track
        l, m, r = 27, 62.5, 98
        places = [(m, 10), (r, 47), (r, 89), (l, 89), (l, 47)] if n == 5 else [(l, 10), (r, 10), (r, 50), (r, 90), (l, 90), (l, 50)]
        heads = [(r, 27, 90), (r, 69, 90), (m, 89, 180), (l, 69, 270), (l, 27, 270)] if n == 5 else \
            [(m, 10, 0), (r, 31, 90), (r, 71, 90), (m, 90, 180), (l, 71, 270), (l, 31, 270)]
        way = f'<rect x="{l}" y="10" width="{r - l}" height="{79 if n == 5 else 80}" rx="12"/>'
    items = "".join(f'<li class="box{key}" style="left:{x / wide:.1%};top:{y:.1f}%">{rich(text)}</li>' for (x, y), (key, text, _, _) in zip(places, row))
    arrows = "".join(f'<path d="M-3 -3.4L2 0L-3 3.4" transform="translate({x:.1f} {y:.1f}) rotate({t:.0f})"/>' for x, y, t in heads)
    return f'<div class="cycle"><svg viewBox="0 0 {wide} 100" aria-hidden="true">{way}{arrows}</svg><ol>{items}</ol></div>'


def _steps(parts, lang):
    """`Pack | Close | Send`: what somebody does, one after the other."""
    if not 2 <= len(parts) <= 7:
        raise ValueError(f"has {len(parts)} steps. It needs 2 to 7.")
    return f'<ol class="howto">{"".join(f"<li class={chr(34)}step{key}{chr(34)}><span>{rich(text)}</span></li>" for key, text in map(marked, parts))}</ol>'


def cells(parts, least, most, like):
    """The rows of a table: `a :: b :: c`, all with the same number of cells."""
    rows = [(key, [x.strip() for x in part.split("::")]) for key, part in map(marked, parts)]
    size = len(rows[0][1])
    if not least <= size <= most:
        raise ValueError(f"`{parts[0]}` has {size} cells. It needs {least} to {most}, like `{like}`.")
    for (_, row), part in zip(rows, parts):
        if len(row) != size or not all(row):
            raise ValueError(f"`{part}` needs {size} cells with a text, like the first one. The sign between two cells is `::`.")
    return rows


def _table(parts, lang):
    """`Valve :: Side | Tricuspid :: right | Mitral :: left`. The first row is the head."""
    rows = cells(parts, 2, 5, "Valve :: Side")
    if not 3 <= len(rows) <= 9:
        raise ValueError(f"has {len(rows)} rows. It needs 3 to 9: the head, and 2 to 8 rows.")
    number_column = [all(re.fullmatch(rf"(?:{MONEY})?{VALUE}(?:\s?\S{{1,3}})?", row[i]) for _, row in rows[1:]) for i in range(len(rows[0][1]))]
    line = lambda row, tag: "".join(f'<{tag if i else "th"}{" class=num" if n else ""}>{rich(x)}</{tag if i else "th"}>' for i, (x, n) in enumerate(zip(row, number_column)))
    body = "".join(f'<tr class="row{key}">{line(row, "td")}</tr>' for key, row in rows[1:])
    return f'<div class="gridbox"><table class="grid"><thead><tr>{line(rows[0][1], "th")}</tr></thead><tbody>{body}</tbody></table></div>'


def branches(parts):
    """`Heart > Right side, Left side | Right side > Atrium` -> (root, {name: [names below]}, names with *)"""
    root, below, marks = None, {}, set()
    for part in parts:
        top, arrow, rest = part.partition(">")
        names = []
        for x in [top, *rest.split(",")]:
            key, x = marked(x.strip())
            marks |= {x} if key else set()
            names.append(x)
        if not arrow or not all(names):
            raise ValueError(f"`{part}` looks like `Heart > Right side, Left side`.")
        if root is None:
            root, below[names[0]] = names[0], []
        elif names[0] not in below:
            raise ValueError(f"`{names[0]}` is not in the tree yet. A line starts with a name from a line before.")
        for x in names[1:]:
            if x in below:
                raise ValueError(f"`{x}` stands twice in the tree.")
            below[names[0]].append(x)
            below[x] = []
    return root, below, marks


def depth(below, name):
    return 1 + max((depth(below, x) for x in below[name]), default=0)


def _tree(parts, lang):
    """What belongs to what: `Heart > Right side, Left side | Right side > Right atrium, Right ventricle`"""
    root, below, marks = branches(parts)
    if depth(below, root) > 4 or max(map(len, below.values())) > 6:
        raise ValueError("is too large. 4 levels and 6 names below one name are the limit.")

    def draw(name):
        more = f'<ul>{"".join(map(draw, below[name]))}</ul>' if below[name] else ""
        return f'<li><span class="box{" key" if name in marks else ""}">{rich(name)}</span>{more}</li>'
    return f'<ul class="tree">{draw(root)}</ul>'


def _pair(parts, lang):
    """Two or three things side by side: `Veins :: to the heart | Arteries :: away from the heart`"""
    if not 2 <= len(parts) <= 3:
        raise ValueError(f"has {len(parts)} sides. It needs 2 or 3: `pair | Veins :: to the heart | Arteries :: away from the heart`.")
    rows = cells(parts, 2, 6, "Veins :: to the heart")
    sides = "".join(f'<section class="side{key}"><h3>{rich(row[0])}</h3>{"".join(f"<p>{rich(x)}</p>" for x in row[1:])}</section>' for key, row in rows)
    return f'<div class="duo" style="--rows:{len(rows[0][1])};--sides:{len(rows)}">{sides}</div>'


def ticks(top):
    """Round numbers from 0 to a little over `top`: 17,449 -> [0, 5000, 10000, 15000, 20000]"""
    if top <= 0:
        return [0, 1]
    raw = top / 4
    size = 10 ** floor(log10(raw))
    step = next(x * size for x in (1, 2, 2.5, 5, 10) if x * size >= raw * .999)
    return [i * step for i in range(int(-(-top // step)) + 1)]


def _lines(parts, lang):
    """`year :: 0 :: 10 :: 20 | Simple :: 1,000 :: 2,000 :: 3,000 | * Compound :: 1,000 :: 2,594 :: 6,727`: what grows or falls. The first part: the line below."""
    rows = cells(parts, 3, 13, "year :: 0 :: 10 :: 20")
    if not 2 <= len(rows) <= 4:
        raise ValueError(f"has {len(rows) - 1} lines. It needs 1 to 3.")
    (_, (name, *below)), lines = rows[0], rows[1:]
    big = style([x for _, row in lines for x in row[1:]], lang)
    values = [[number(x, big) for x in row[1:]] for _, row in lines]
    marks = ticks(max(map(max, values)))
    try:
        at = [number(x, style(below, lang)) for x in below]
        assert all(a < b for a, b in zip(at, at[1:]))
    except (ValueError, AssertionError):                                    # Monday, Tuesday, …: the same space between all of them
        at = list(range(len(below)))
    x = [100 * (v - at[0]) / (at[-1] - at[0]) for v in at]
    y = lambda v: 100 - 100 * v / marks[-1]
    digits = max(len(f"{v:g}".partition(".")[2]) for v in marks)
    grid = "".join(f'<i style="top:{y(v):.2f}%"><span>{written(v, big, digits)}</span></i>' for v in marks)
    paths = "".join(f'<path class="l{i}{key}" d="M{"L".join(f"{a:.2f} {y(v):.2f}" for a, v in zip(x, row))}"/>' for i, ((key, _), row) in enumerate(zip(lines, values)))
    order = sorted(range(len(lines)), key=lambda i: -values[i][-1])         # the name stands at the end of its line, and never on another name
    place_of, room = {}, 20
    for i in order:
        place_of[i] = max(y(values[i][-1]), max(place_of.values(), default=-room) + room)
    low = 96
    for i in reversed(order):
        low = place_of[i] = min(place_of[i], low)
        low -= room
    names = "".join(f'<li class="l{i}{lines[i][0]}" style="top:{place_of[i]:.1f}%"><span>{rich(lines[i][1][0])}</span><b>{escape(lines[i][1][-1])}</b></li>' for i in order)
    dots = "".join(f'<u class="l{i}" style="top:{y(row[-1]):.2f}%"></u>' for i, row in enumerate(values))
    under = "".join(f'<span style="left:{a:.2f}%">{escape(t)}</span>' for a, t in zip(x, below))
    return (f'<div class="curves"><div class="plot">{grid}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{paths}</svg>{dots}'
            f'<div class="under">{under}</div></div><ul class="names">{names}</ul><p class="axis">{escape(name)}</p></div>')


def _picture(parts, lang, svg=""):
    """A picture with numbers. The names stand next to it: `1 Name | 2 Name`."""
    names = []
    for part in parts:
        n, _, name = part.partition(" ")
        if not n.isdigit() or not name.strip():
            raise ValueError(f"`{part}` needs its number in the picture and a name, like `1 Left atrium`.")
        names.append(f'<li data-n="{escape(n)}"><b>{escape(n)}</b>{rich(name)}</li>')
    return f'<div class="labelled">{svg}<ol class="labels">{"".join(names)}</ol></div>'


# Only authored labels, never authored markup. Each pictogram has a distinct silhouette.
SYMBOLS = {
    "berry": "M9 20Q3 29 23 44Q45 28 39 20Q34 12 24 18Q14 12 9 20Z M24 17L15 7L24 10L33 5L31 14Z M16 24v1m9 5v1m6-9v1",
    "cocoa": "M6 8H42V40H6Z M18 8V40M30 8V40M6 24H42",
    "lemon": "M5 31Q8 7 34 9L40 6L43 14Q40 40 14 39L8 42Z M13 27Q16 18 24 17",
    "user": "M15 14a9 9 0 1 0 18 0a9 9 0 1 0-18 0M6 42a18 15 0 0 1 36 0Z",
    "server": "M5 6H43V21H5ZM5 27H43V42H5ZM11 13h2m5 0h2m-9 21h2m5 0h2",
    "data": "M6 12V36a18 7 0 0 0 36 0V12M6 12a18 7 0 1 0 36 0a18 7 0 1 0-36 0M6 24a18 7 0 0 0 36 0",
    "cloud": "M13 38a10 10 0 1 1 0-20a13 13 0 0 1 25 3a9 9 0 0 1-1 17Z",
    "key": "M22 28a10 10 0 1 1-6-6L33 5H43V15H36V22H29Z",
    "file": "M10 4H29L39 14V44H10ZM29 4V14H39M17 23H32M17 31H29",
    "cell": "M4 24a20 17 0 1 0 40 0a20 17 0 1 0-40 0M14 22a7 7 0 1 0 14 0a7 7 0 1 0-14 0M34 28v2",
    "coin": "M5 24a19 19 0 1 0 38 0a19 19 0 1 0-38 0M12 24a12 12 0 1 0 24 0a12 12 0 1 0-24 0",
    "box": "M5 14L24 4L43 14V34L24 44L5 34ZM5 14L24 24L43 14M24 24V44",
    "arrow": "M4 20H26V9L44 24L26 39V28H4Z",
}


def _caption(value, limit):
    value = value.strip()
    if not value or len(value) > limit:
        raise ValueError(f"Use a visible label of 1 to {limit} characters: {value!r}.")
    return escape(value)


def _illustration(parts, lang):
    """One to four frames. Every symbol and relation is also named in text."""
    if not 1 <= len(parts) <= 4:
        raise ValueError("An illustration needs 1 to 4 frames.")
    frames = []
    for i, part in enumerate(parts, 1):
        title, sep, row = part.partition("::")
        items = row.split("+")
        if not sep or not 1 <= len(items) <= 4:
            raise ValueError("Use caption :: symbol label + symbol label (1 to 4 symbols).")
        figures = []
        for item in items:
            icon, _, label = item.strip().partition(" ")
            if icon not in SYMBOLS:
                raise ValueError(f"Unknown illustration symbol {icon!r}. Choose from {', '.join(SYMBOLS)}.")
            figures.append(f'<span class="v-item"><svg aria-hidden="true" viewBox="0 0 48 48" class="v-{icon}">'
                           f'<path d="{SYMBOLS[icon]}"/></svg>{_caption(label, 28)}</span>')
        frames.append(f'<div class="v-frame"><strong>{i}. {_caption(title, 90)}</strong>'
                      f'<div class="v-row">{"".join(figures)}</div></div>')
    return f'<div class="v-story">{"".join(frames)}</div>'


def _branch(parts, lang):
    if not 3 <= len(parts) <= 5:
        raise ValueError("A branch needs a question and 2 to 4 paths.")
    paths = []
    for part in parts[1:]:
        label, _, result = part.partition("::")
        paths.append(f'<div><strong>{_caption(label, 32)}</strong><span aria-hidden="true"> ↓ </span>{_caption(result, 80)}</div>')
    return f'<div class="v-branch"><strong>{_caption(parts[0], 90)}</strong><div>{"".join(paths)}</div></div>'


KINDS = {"illustration": _illustration, "branch": _branch, "timeline": _timeline, "bars": _bars, "boxes": _boxes, "picture": _picture, "cycle": _cycle, "steps": _steps, "table": _table, "tree": _tree,
         "pair": _pair, "lines": _lines}


def broad(d):
    """This diagram needs the whole width of the page."""
    kind, parts = d["kind"], d["parts"]
    if kind == "table":
        return parts[0].count("::") > 2 or max(len(x) for x in parts) > 60
    if kind == "tree":
        root, below, _ = branches(parts)
        return depth(below, root) > 2
    return kind in ("timeline", "boxes", "illustration", "branch") or kind == "pair" and len(parts) > 2


def code(text):
    """The lines of a program. A line that starts with `* ` is the important one."""
    rows = [(" key", line[2:]) if line.startswith("* ") else ("", line) for line in text.strip("\n").split("\n")]
    return f'<pre class="code">{"".join(f"<code class={chr(34)}line{key}{chr(34)}>{escape(line) or chr(160)}</code>" for key, line in rows)}</pre>'


def diagram(d, lang, **more):
    """{"kind": "bars", "parts": ["start 1,000", …]} -> HTML"""
    if not d["parts"] or not all(d["parts"]):
        raise ValueError("the diagram has an empty part.")
    return KINDS[d["kind"]](d["parts"], lang, **more)


def problem(d, lang):
    """What is wrong in the line of a diagram, or None."""
    try:
        if d["kind"] in KINDS:
            diagram(d, lang)
    except ValueError as e:
        return str(e)


# the map of the KTs

BOX_W, BOX_H, GAP_X, GAP_Y = 148, 52, 24, 16
APART, ROOM = 48, 860                                                       # between two groups; so wide that a small window shows it without scrolling


def groups(ids, needs):
    """KTs that hang together, in the order of the course."""
    out = []
    for k in ids:
        near = [g for g in out if any(n in needs.get(k, ()) or k in needs.get(n, ()) for n in g)]
        out = [g for g in out if g not in near] + [[*(n for g in near for n in g), k]]
    order = {k: i for i, k in enumerate(ids)}
    return sorted((sorted(g, key=order.get) for g in out), key=lambda g: order[g[0]])


def layout(ids, needs):
    """Places the KTs from the base (left) to what needs it (right).

    Returns {"width", "height", "at": {id: (x, y)}, "lines": [(from, to, [points])]}. x, y = top left corner.
    Groups without a connection stand beside each other, each one as high as there is room: the map is never one long column.
    """
    maps = [one_group(g, needs) for g in groups(list(ids), needs)]
    room, places, at, lines = max([ROOM, *(m["width"] for m in maps)]), [], {}, []
    for m in maps:
        w, h = m["width"], m["height"]
        spots = [x for x in (0, *(a + c + APART for a, _, c, _ in places)) if x + w <= room]
        y, x = min((max((b + d + GAP_Y * 2 for a, b, c, d in places if a < x + w + APART and x < a + c + APART), default=0), x) for x in spots)
        places.append((x, y, w, h))
        at |= {k: (x + a, y + b) for k, (a, b) in m["at"].items()}
        lines += [(p, q, [(x + a, y + b) for a, b in points]) for p, q, points in m["lines"]]
    return {"width": max((x + w for x, _, w, _ in places), default=0), "height": max((y + h for _, y, _, h in places), default=0), "at": at, "lines": lines}


def one_group(ids, needs):
    up = {k: [n for n in dict.fromkeys(needs.get(k, ())) if n in set(ids) and n != k] for k in ids}
    above = {}

    def all_above(k):
        if k not in above:
            above[k] = set()                                                # also stops at a circle
            above[k] = set().union(*({n} | all_above(n) for n in up[k])) if up[k] else set()
        return above[k]

    for k in ids:
        all_above(k)
    up = {k: [n for n in v if not any(n in above[o] for o in v if o != n)] for k, v in up.items()}    # A > B > C says A > C, too
    level = {}

    def depth(k, seen=()):
        if k not in level:
            level[k] = 1 + max((depth(n, (*seen, k)) for n in up[k] if n not in seen), default=-1)
        return level[k]

    for k in ids:
        depth(k)
    # a long line gets a small invisible stop in every column that it passes
    rows = [[] for _ in range(max(level.values(), default=-1) + 1)]
    for k in ids:
        rows[level[k]].append(k)
    links, chains = [], []
    for k in ids:
        for n in (n for n in up[k] if level[n] < level[k]):                 # a circle is a mistake: that line is left out
            chain = [n, *((n, k, i) for i in range(level[n] + 1, level[k])), k]
            for i, stop in enumerate(chain[1:-1], level[n] + 1):
                rows[i].append(stop)
            links += zip(chain, chain[1:])
            chains.append(chain)
    left, right = {}, {}
    for a, b in links:
        right.setdefault(a, []).append(b)
        left.setdefault(b, []).append(a)
    best, count = [r[:] for r in rows], crossings(rows, links)
    for turn in range(24):                                                  # every KT moves to the middle of its neighbours
        to_right = turn % 2 == 0
        for i in range(1, len(rows)) if to_right else range(len(rows) - 2, -1, -1):
            other = {k: j for j, k in enumerate(rows[i - 1 if to_right else i + 1])}
            near = left if to_right else right
            now = {k: j for j, k in enumerate(rows[i])}
            rows[i].sort(key=lambda k: (sum(other[n] for n in near[k]) / len(near[k])) if k in near else now[k])
        if (c := crossings(rows, links)) < count:
            best, count = [r[:] for r in rows], c
    rows = best
    tall = lambda k: BOX_H if k in level else 10
    y = {}
    for r in rows:
        at = 0
        for k in r:
            y[k] = at + tall(k) / 2
            at += tall(k) + GAP_Y
    for turn in range(40):                                                  # then every column moves close to its neighbours
        for r in rows if turn % 2 == 0 else rows[::-1]:
            want = [sum(y[n] for n in near) / len(near) if (near := left.get(k, []) + right.get(k, [])) else y[k] for k in r]
            place(r, want, y, tall)
    low = min((y[k] - tall(k) / 2 for r in rows for k in r), default=0)
    y = {k: v - low for k, v in y.items()}
    x = {k: i * (BOX_W + GAP_X) for i, r in enumerate(rows) for k in r}
    lines = []
    for chain in chains:
        points = [(x[chain[0]] + BOX_W, y[chain[0]])]
        for stop in chain[1:-1]:
            points += [(x[stop] + 12, y[stop]), (x[stop] + BOX_W - 12, y[stop])]
        lines.append((chain[0], chain[-1], points + [(x[chain[-1]], y[chain[-1]])]))
    return {"width": max(0, len(rows) * (BOX_W + GAP_X) - GAP_X), "height": max((y[k] + tall(k) / 2 for k in y), default=0),
            "at": {k: (x[k], y[k] - BOX_H / 2) for k in ids}, "lines": lines}


def crossings(rows, links):
    at = {k: (i, j) for i, r in enumerate(rows) for j, k in enumerate(r)}
    columns = {}
    for a, b in links:
        columns.setdefault(at[a][0], []).append((at[a][1], at[b][1]))
    return sum((a - c) * (b - d) < 0 for pairs in columns.values() for i, (a, b) in enumerate(pairs) for c, d in pairs[:i])


def place(row, want, y, tall):
    """Puts one column as near as possible to the wanted places, without touching each other."""
    groups = []                                                             # [members, sum of wishes for the first member]
    for k, w in zip(row, want):
        groups.append([[k], w - tall(k) / 2])
        while len(groups) > 1:
            (a, wa), (b, wb) = groups[-2:]
            size = sum(tall(n) + GAP_Y for n in a)
            if wa / len(a) + size <= wb / len(b):
                break
            groups[-2:] = [[a + b, wa + wb - size * len(b)]]
    for members, wish in groups:
        at = wish / len(members)
        for k in members:
            y[k] = at + tall(k) / 2
            at += tall(k) + GAP_Y


def path(points):
    """Soft curves through the points, always leaving and arriving straight."""
    d = f"M{points[0][0]:.0f} {points[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        m = (x0 + x1) / 2
        d += f"L{x1:.0f} {y1:.1f}" if abs(y0 - y1) < .5 else f"C{m:.0f} {y0:.1f} {m:.0f} {y1:.1f} {x1:.0f} {y1:.1f}"
    return d


# the width of every letter in 1/100 of the letter size, measured with the font of the pages (Recursive draws them in steps of 5). All others: 60
LETTERS = {30: " ", 35: "ijl.,;:!¡'", 40: "f()", 45: "r[]-", 50: "ctIJ", 55: "szEFL", 65: "ADGHNOQUVY", 80: "wM…", 85: "m", 95: "W", 100: "→", 105: "@"}
WIDTH = {c: w / 100 for w, group in LETTERS.items() for c in group}


def wide(text, size=14.5):
    """How wide a name is in the map."""
    plain = (c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))     # é is as wide as e
    return size * sum(WIDTH.get(c, .6) for c in plain)


def two_lines(text, room=BOX_W - 8):
    """Breaks a name into 2 lines of about the same width. What does not fit ends with "…"."""
    def fit(line):
        whole = line
        while wide(line if line == whole else line + "…") > room:
            line = line[:-1].rstrip()
        return line if line == whole else line + "…"

    words = text.split()
    if wide(text) <= room or len(words) == 1:
        return [fit(text)]
    cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return [fit(line) for line in min(cuts, key=lambda c: max(map(wide, c)))]


def graph(ids, needs, names):
    """The map as SVG. The page adds the colours: every KT is <g class="kt" data-kt="id">."""
    p = layout(ids, needs)
    w, h = p["width"] + 14, p["height"] + 14                                # the circle stands on the top left corner
    lines = "".join(f'<path d="{path(points)}" data-from="{a}" data-to="{b}"/>' for a, b, points in p["lines"])
    boxes = []
    for k, (x, y) in p["at"].items():
        text = two_lines(names[k])
        first = BOX_H / 2 + 5 - (len(text) - 1) * 8.5
        spans = "".join(f'<tspan x="{BOX_W // 2}" y="{first + i * 17:.1f}">{escape(line)}</tspan>' for i, line in enumerate(text))
        boxes.append(f'<g class="kt" data-kt="{k}" transform="translate({x:.0f} {y:.1f})" tabindex="0" role="button">'
                     f'<title>{escape(names[k])}</title><rect width="{BOX_W}" height="{BOX_H}" rx="12"/><text>{spans}</text></g>')
    return (f'<svg class="map" viewBox="-11 -11 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" style="--w:{w:.0f}px" role="group">'
            f'<g class="lines">{lines}</g>{"".join(boxes)}</svg>')
