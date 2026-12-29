"""Texts that Claude sends to the student as they are: the syllabus before the yes, and the journey after it.

All titles, minutes and pages come from the files of the course, and all dates from the forecast. So the chat, the files and
the pages always say the same. The words around them can be in the language of the student.
"""
import json
import re
from collections import Counter
from datetime import date, timedelta

from . import forecast
from .files import ASSETS, MINUTES, day
from .limits import CLASSES, count

SHORT = 15                                                                  # more classes: one line for a module
ONE_LOOK = 26_000                                                           # letters: a longer answer of a command is cut in the chat
A_CLASS, A_PICTURE = 85, 40                                                 # words: 3 new ideas need that many at least, and a picture is explained with so many


def texts(lang):
    return json.loads((ASSETS / f"{lang}.json").read_text("utf-8"))


class Words:
    """t("classes", 1) -> "1 class", t("classes", 3) -> "3 classes"."""

    def __init__(self, lang):
        self.all, self.first = texts(lang), "1º" if lang == "pt-BR" else 1  # the first day of a month

    def __call__(self, key, n=None, **values):
        key = key + "_1" if n == 1 and key + "_1" in self.all else key
        return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], n)), self.all[key])

    def day(self, d, today):
        return self("date" if 0 <= (d - today).days < 300 else "date_year", day=self.first if d.day == 1 else d.day, month=self.all["months"][d.month - 1], year=d.year)

    def share(self, part):
        return f"{round(100 * part)}%"

    def time(self, minutes):
        return self("minutes", minutes) if minutes < 60 else f"{minutes // 60} h" + (f" {minutes % 60} min" if minutes % 60 else "")


def pages(c, where):
    """S01-p1, S01-p2, S01-p5, S03 -> 'slides.pdf (1–2, 5), photo.jpg'. A file that is used completely has only its name."""
    out, said = {}, []
    for w in where:
        sid, _, page = w.partition("-")
        out.setdefault(sid, []).append(page)
    for sid, some in out.items():
        top = c.report.get(sid) or {}
        name, parts = (top.get("file") or sid).rsplit("/", 1)[-1], []
        if any(re.match(r"\d+ part", f) for f in top.get("facts", [])) or {f"{sid}-{p}" for p in some} >= {w for w in c.raw if w.startswith(sid + "-")}:
            some = []                                                       # the student does not know the parts of a long text
        for p in some:
            n = int(p[1:]) if re.fullmatch(r"p\d+", p) else None
            last = parts[-1][1] if parts else None
            if n and last and last < n and not any(f"{sid}-p{k}" in c.raw for k in range(last + 1, n)):     # skipped pages make no gap
                parts[-1][1] = n
            elif p:
                parts.append([n, n] if n else [p.removeprefix("sheet-"), None])
        told = [str(a) if b in (a, None) else f"{a}–{b}" for a, b in parts]
        told = told if len(told) <= 6 else [*told[:4], "…", told[-1]]
        said.append(name + (f" ({', '.join(told)})" if told else ""))
    return ", ".join(said)


def home(c):
    """{class: number of KTs}, as far as kt.txt is written."""
    return Counter(x["home"] for x in c.kts.values() if x["home"])


def plan(c, today):
    """(minutes a day, questions a day, day of the exam, days until the exam). Without an exam: None, 0."""
    minutes = c.course.get("minutes_a_day", 20)
    exam = day(c.course.get("exam_date"))
    return minutes, MINUTES[minutes], exam, max(0, (exam - today).days) if exam else 0


def time(c, t, today):
    """The lines about the time: until the exam, or until most of it is mastered."""
    stops, (minutes, goal, exam, left) = forecast.stops(c.index["modules"], home(c)), plan(c, today)
    after = lambda days: t.day(today + timedelta(days=days), today)
    if not left:
        got = forecast.look(stops, minutes, goal)
        a, b = (after(max(x, got["read"][1])) for x in got["mastered"])     # a quick student masters most of it before a typical one has read all
        return [t("study_read", minutes, date=after(got["read"][1])), t("study_mastered", 1 if a == b else 2, a=a, b=b)]
    got, fits = forecast.look(stops, minutes, goal, left), forecast.fits(stops, minutes, goal, left)
    out = [t("study_read", minutes, date=after(got["read"][1]))] if fits != "no" else []
    out.append(t("study_exam_" + fits, minutes, date=t.day(exam, today)))
    if fits != "yes":                                                       # the share only here: with enough time it would sound like a promise
        a, b = sorted(min(95, round(20 * x) * 5) for x in got["share"])
        out.append(t("study_soon") if b < 10 else t("study_share", 1 if a == b else 2, a=a, b=b))
        more = next((m for m in MINUTES if m > minutes and forecast.fits(stops, m, MINUTES[m], left) == "yes"), None)
        room = {}                                                           # {how many classes: with how many minutes}. More minutes only when they help
        for m in ({minutes} if more else {max(MINUTES), minutes}) if fits == "no" else ():
            n = forecast.room(left, m, MINUTES[m])
            room[n] = min(m, room.get(n, m))
        out += [t("study_room", n, m=m) for n, m in sorted(room.items())]
        out += [t("study_more", more)] if more else []
    return out


def syllabus(c, lang=None, today=None):
    """The whole course on one screen. Until the student has said yes, it ends with the question."""
    x, today = c.index, today or date.today()
    t = Words(lang or c.course.get("language") or "en")
    classes = c.classes_in_order()
    out = [f"**{t('syllabus')}: {c.course.get('name', x['course'])}**", "", f"{t('syllabus_end')}:", *(f"- {g['text']}" for g in x["goals"]), "",
           f"{t('syllabus_for')}: {x['for']}  ", f"{t('syllabus_before')}: {x['before']}"]
    for i, m in enumerate(x["modules"], 1):
        name, minutes = f"**{t('module')} {i}: {m['title']}**", t.time(sum(y["minutes"] or 0 for y in m["classes"]))
        if len(classes) > SHORT:
            out += ["", f"{name} · {t('classes', len(m['classes']))} · {minutes}  ", " · ".join(y["title"] for y in m["classes"]) + "  "]
        else:
            parts = {p["id"]: p["title"] for p in m["parts"]}
            out += ["", f"{name} · {minutes}"]
            for n, y in enumerate(m["classes"], 1):
                if part := parts.pop(y["part"], None):                      # the first class of a submodule
                    out += ["", f"*{part}*", ""]
                out.append(f"{n}. {y['title']} · {t('minutes', y['minutes'])}")
            out.append("")
        out.append(f"*{t('syllabus_from')}: {pages(c, m['from'])}*")
    if left := [y for y in x["not_included"] if not y["empty"]]:
        out += ["", f"**{t('left_out')}**", *(f"- {y['text']}" + (f" · *{pages(c, y['from'])}*" if y["from"] else "") for y in left)]
    size = t("study_size", classes=t("classes", len(classes)), time=t.time(sum(y["minutes"] or 0 for y in classes)))
    out += ["", f"**{t('study_time')}:** {size}", *(f"- {line}" for line in time(c, t, today)), "", f"*{t('study_estimate')}*"]
    return out if c.course.get("approved") else [*out, "", t("approve")]


def journey(c, lang=None):
    """The way of the student, from module 1, class 1 to the last task."""
    x, j = c.index, c.journey
    t = Words(lang or c.course.get("language") or "en")
    names, neutral = j["names"] or {}, not j["names"]
    classes = c.classes_in_order()
    called = lambda what, n: f"{t(what)} {n}" if neutral else t({"module": "journey_part", "class": "journey_stop"}[what], name=f"{names[what]} {n}", n=n)
    out = [f"**{t('journey')}: {c.course.get('name', x['course'])}**" + ("" if neutral else f" · {j['theme']}"), "",
           f"- {t('journey_from')}: {classes[0]['title']}", f"- {t('journey_to')}: {j['goal']}"]
    for i, m in enumerate(x["modules"], 1):
        out += ["", f"**{called('module', i)}: {m['title']}**  ", j["lines"].get(m["id"], "")]
        if len(classes) <= SHORT or i == 1:
            out += [f"- {called('class', n)}: **{y['title']}**, {t('minutes', y['minutes'])}. {j['lines'].get(y['id'], '')}" for n, y in enumerate(m["classes"], 1)]
            out.append(f"- {names.get('exam', t('exam'))}: {t('module_exam')}")
        else:
            out.append(f"- {t('classes', len(m['classes']))}: " + " · ".join(y["title"] for y in m["classes"]))
    return [*out, "", f"**{t('finish')}**: {t('finish_text')}"]


def progress(s, lang=None):
    """What the student has mastered, ready for the chat. The same numbers as on the dashboard."""
    d = s.state()
    c, kts, dash = s.c, d["kts"], d["dash"]
    t = Words(lang or c.course.get("language") or "en")
    name = lambda k: s.kts[k]["name"]
    done = lambda k: kts[k]["status"] in ("mastered", "refresh")
    out = [f"**{t('progress')}: {c.course.get('name', '')}**", ""]
    if d["first"]:
        return [*out, f"{t('first_day' if d['nowReady'] else 'module_soon')}."]
    out += [f"- **{dash['mastered']}** {t('mastered_big', of=len(kts))}", f"- {t('average')}: {t.share(dash['average'])}"]
    if dash["ready"]:
        need = f". {t('pass_needed', share=t.share(dash['ready']['pass']))}" if dash["ready"]["pass"] else ""
        out.append(f"- {t('ready_for_exam')}: {t.share(dash['ready']['now'])} ({t('an_estimate')}){need}")
    for i, m in enumerate(c.index["modules"], 1):
        mine = [k for k in kts if (s.kts[k]["home"] or "").startswith(m["id"])]
        if mine:
            out += ["", f"**{t('module')} {i}: {m['title']}** · {t('mastered_of', sum(map(done, mine)), of=len(mine))}"]
            for status in ("mastered", "refresh", "almost", "learning", "new"):
                if some := [name(k) for k in mine if kts[k]["status"] == status]:
                    out.append(f"- {t('status_' + status)}: {', '.join(some)}")
    if dash["weak"]:
        out += ["", f"**{t('improve')}**"]
        for w in dash["weak"]:
            page = _page(c, w["other"] if w["why"] == "base_weak" else w["kt"])
            out.append(f"- {name(w['kt'])}: {t(w['why'], w.get('n'), other=name(w['other']) if w.get('other') else '')}" + (f" · *{page}*" if page else ""))
    r, train = dash["review"], dash["gym"]["kts"]
    out += ["", f"{t('review')}, {t('today')}: {t('questions', r['questions'])}, {t('about_minutes', r['minutes'])}" if r["questions"] else t("no_review") if not r["asked"] else t("review_done")]
    if train:
        out += ["", f"{t('nav_gym')}, {t('today')}: {t('gym_n', len(train))} ({', '.join(map(name, train))})"]
    return out


def _page(c, k):
    """The pages in the files of the student that explain this KT."""
    for x in c.classes.values():
        for t in (t for ch in x["chapters"] for t in ch["topics"]):
            if k in t.get("kt", []):
                return pages(c, t.get("from", []))


def outline(c, start=None):
    """For Claude: every page with its title and its number of words, so the shape of a large file is clear without reading it.
    Too long for one look? It stops, and `start` is the page where the next look begins."""
    lines, at, now, last = [], {}, None, None                               # at: {page: line}
    for where, x in c.raw.items():
        sid, _, page = where.partition("-")
        if sid != now:
            now, last, top = sid, None, c.report.get(sid) or {}
            lines.append((sid, f"{sid} {top.get('file') or ''} | {' | '.join(f for f in top.get('facts', []) if '✔' not in f)}"))
            if parts := _chapters(c, sid):
                lines.append((sid, f"  chapters: {' · '.join(parts)}"))
        words, new = count(x["text"].replace("> Picture:", "")), "picture: later" in (c.report.get(where) or {}).get("facts", [])
        title = (x["title"][:70] or "(no title)") + "*" * new
        if page and last and last[1] == (x["title"], new):                  # the same title on several pages: one line
            last[2] += words
            lines[-1] = (last[3], f"  {last[0]} to {page} {title} ({last[2]})")
        else:
            last = [page or "text", (x["title"], new), words, where]
            lines.append((where, f"  {last[0]} {title} ({words})"))
        at[where] = len(lines) - 1
    first = at.get(start, 0)
    out, size = ["(words on this page)   * = a picture that you have not seen"], 0
    if first:
        out.append(next(text for where, text in lines if where == start.split("-")[0]))
    for n, (where, text) in enumerate(lines[first:], first):
        size += len(text) + 1
        if size > ONE_LOOK and n > first:
            return [*out, f"… and {len(lines) - n} more lines: `outline --from {where}`"]
        out.append(text)
    return out


def _chapters(c, sid):
    """The chapters that the file itself has, without those that are only the title of their page."""
    path = c.folder / "2-raw-content" / "report.md"
    for line in path.read_text("utf-8-sig", "replace").splitlines() if path.exists() else ():
        if line.startswith(f"# {sid} contents: "):
            some = [re.match(r"(p\d+) (.+)", x) for x in line.split(": ", 1)[1].split(" · ")]
            return [m[0] for m in some if m and m[2].casefold() != (c.raw.get(f"{sid}-{m[1]}") or {}).get("title", "").casefold()]


def room(c, today=None):
    """For Claude: how large the course can be, until the exam and with this material."""
    minutes, goal, _, left = plan(c, today or date.today())
    some = lambda n: f"{n} class{'es' * (n > 1)}"
    time = forecast.room(left, minutes, goal) if left else CLASSES
    out = f"Exam in {left} day{'s' * (left > 1)}, {minutes} minutes a day: there is time for about {some(time)} of 12 minutes, with the reviews." \
        if left else f"No exam date: the content decides how many classes the course has. {minutes} minutes a day."
    words = sum(count(x["text"].replace("> Picture:", "")) + A_PICTURE * ("picture: later" in (c.report.get(w) or {}).get("facts", [])) for w, x in c.raw.items())
    most = max(1, round(words / A_CLASS))
    return out if most >= time else f"{out} But the files have only about {words} words: material for {some(most)} at most. " \
                                    "More classes would need facts that are not there. Only formulas and lists of words give more."
