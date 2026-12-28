"""The map of a course: what every KT needs, where it is explained, and what is asked about it.

kt.txt is the only file that somebody writes. From it, the pages and the questions a script makes
  graph.md     the map as a picture, for the student. VS Code shows it
  coverage.md  what is there and what is missing, for Claude
  map.json     the same links for a program, in both directions
"""
import difflib
import json
import re

from .draw import two_lines
from .extract import ranges
from .files import ASSETS, Problem, near, plain

NEEDS, A_PAGE, A_CLASS = 4, 3, 8                                            # needs of one KT, new KTs on one page and in one class
A_KT = 3.2                                                                  # minutes of class for one KT, until kt.txt exists
FILES = ("graph.md", "coverage.md", "map.json")
KT = "4-knowledge/kt.txt"
LITTLE = set("a an the of in on to for and or el la los las un una de del en y o e os as um uma do da dos das em no na nos nas para por with con com".split())


def active(c):
    return {k: x for k, x in c.kts.items() if not x["retired"]}


def above(kts):
    """{KT: everything that it needs, directly or not}. A circle does not stop it."""
    out = {}
    for k in kts:
        seen, todo = set(), [n for n in kts[k]["needs"] if n in kts]
        while todo:
            if (n := todo.pop()) not in seen:
                seen.add(n)
                todo += [x for x in kts[n]["needs"] if x in kts]
        out[k] = seen
    return out


def pairs(kts, rel):
    """`vs` and `with` count in both directions, also when only one line says it."""
    return sorted({tuple(sorted((k, n), key=list(kts).index)) for k, x in kts.items() for n in x[rel] if n in kts and n != k}, key=lambda p: [list(kts).index(k) for k in p])


def pages(c):
    """Every page in the order of the course: {"class", "nr", "title", "path", "line", "topic"}"""
    out = []
    for cid in [x["id"] for x in c.classes_in_order() if x["id"] in c.classes]:
        x = c.classes[cid]
        for nr, t in enumerate((t for ch in x["chapters"] for t in ch["topics"]), 1):
            out.append({"class": cid, "nr": nr, "title": t["title"], "path": x["path"], "line": t["line"], "topic": t})
    return out


def homes(every):
    """{KT: the page that explains it}, from all pages in their order."""
    out = {}
    for p in every:
        for k in p["topic"].get("kt", ()):
            out.setdefault(k, p)
    return out


def bare(name):
    """'Las válvulas de la salida' -> {'valvula', 'salida'}: two names with the same words are the same name."""
    words = set(re.findall(r"\w+", plain(name)))
    return frozenset(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words - LITTLE or words)


def circles(kts):
    """[[a, b, c]] for a needs b, b needs c, c needs a. Always the shortest way back to the first one."""
    clean = {k: {"needs": [n for n in x["needs"] if n in kts and n != k]} for k, x in kts.items()}     # a KT that names itself is a problem of its own
    out, up = [], above(clean)
    left = [k for k in kts if k in up[k]]
    while left:
        start, came, todo = left[0], {}, [left[0]]
        while start not in came:
            k = todo.pop(0)
            for n in clean[k]["needs"]:
                if n not in came:
                    came[n] = k
                    todo.append(n)
        way = [came[start]]
        while way[-1] != start:
            way.append(came[way[-1]])
        out.append(way[::-1])
        left = [k for k in left if k not in way]
    return out


def problems(c):
    """What is wrong in the map, and between the map and the pages."""
    found = []
    bad = lambda path, line, text: found.append(Problem(path, line, text))
    if not c.kts:
        return found
    _relations(c, lambda line, text: bad(KT, line, text))
    if c.index:
        _places(c, lambda line, text: bad(KT, line, text))
        _pages(c, bad)
        _sources(c, bad)
    return found


def _relations(c, bad):
    kts = active(c)
    up, in_circle, order = above(kts), set(), list(kts)
    for way in circles(kts):
        in_circle |= set(way)
        bad(kts[way[0]]["line"], f"a circle: {' needs '.join(f'`{k}`' for k in [*way, way[0]])}. Nobody could learn the first one. Take one link out.")
    for i, (k, x) in enumerate(kts.items()):
        needs = [n for n in x["needs"] if n in kts]
        if len(needs) > NEEDS:
            bad(x["line"], f"`{k}` needs {len(needs)} KTs. {NEEDS} is the limit: name only the nearest ones.")
        for n in needs:
            if by := next((o for o in needs if o != n and n in up[o] and o not in up[n]), None):
                bad(x["line"], f"`{k}` needs `{n}`, but `{by}` needs it already. Take `{n}` out.")
            elif order.index(n) > i and k not in up[n]:
                bad(x["line"], f"`{k}` needs `{n}`, but `{n}` stands later in the course. Change the order, or the link.")
        for rel in ("needs", "vs", "with"):
            for n in x[rel]:
                if c.kts.get(n, {}).get("retired"):
                    bad(x["line"], f"`{rel}` names `{n}`, and this KT is retired.")
        if any("…" in line for line in two_lines(x["name"])):
            bad(x["line"], f"the name `{x['name']}` is too long for the map. About 30 letters fit.")
    confused = {frozenset(p) for p in pairs(kts, "vs")}
    names = [(k, bare(x["name"]), x["name"].casefold()) for k, x in kts.items() if x["name"]]
    for i, (k, words, name) in enumerate(names):
        for k2, words2, name2 in names[:i]:
            if words == words2:
                bad(kts[k]["line"], f"`{kts[k]['name']}` and `{kts[k2]['name']}` are the same name (line {kts[k2]['line']}). The same idea? Keep one. Two ideas? Two clear names.")
            elif frozenset((k, k2)) not in confused and 2 * min(len(name), len(name2)) > .92 * (len(name) + len(name2)) \
                    and difflib.SequenceMatcher(None, name, name2, False).ratio() > .92:
                bad(kts[k]["line"], f"`{kts[k]['name']}` is almost the same name as `{kts[k2]['name']}` (line {kts[k2]['line']}). The same idea? Keep one. Easy to confuse? Write it in `vs`.")
    for k in dict.fromkeys(e.get("topic") or e["question"].rsplit("-", 1)[0] for e in c.history):
        if k not in c.kts:
            bad(max((x["line"] for x in c.kts.values()), default=1), f"`{k}` is gone, but the student has answers for it. Ids never change: write its line again, and if it is not needed any more, below `# retired`.{near(k, c.kts)}")


def _places(c, bad):
    """Every KT stands below its class, every class has some, and the order is the order of the course."""
    order, kts, said, last = [x["id"] for x in c.classes_in_order()], active(c), set(), -1
    for k, x in kts.items():
        home = x["home"]
        if home is None:
            if None not in said:
                bad(x["line"], f"`{k}` stands below no class. Write the class that explains it in a line before: `# M01-C01`.")
        elif home not in order:
            if home not in said:
                bad(x["line"], f"{home} is not in the syllabus.{near(home, order)}")
        else:
            if order.index(home) < last and home not in said:
                bad(x["line"], f"{home} stands after {order[last]}. Write the classes in the order of the syllabus.")
            last = max(last, order.index(home))
        said.add(home)
    for cid in order[:last + 1]:                                            # what comes later may still be missing
        n = [x for x in kts.values() if x["home"] == cid]
        if not n:
            bad(1, f"{cid} has no KT. What does the student know after this class?")
        elif len(n) > A_CLASS:
            bad(n[A_CLASS]["line"], f"{cid} has {len(n)} KTs. {A_CLASS} is the limit: join some, or make two classes, and tell the student.")


def _pages(c, bad):
    """One home page for every KT, and nothing is used before it is explained."""
    kts, every = active(c), pages(c)
    home, at = homes(every), {id(p["topic"]): i for i, p in enumerate(every)}
    order = [x["id"] for x in c.classes_in_order()]
    where = lambda p, cid: f"on the page `{p['title']}`" if p["class"] == cid else f"in {p['class']}, on the page `{p['title']}`"

    def early(k, p):
        """Is this KT explained later than this page? A class without a file yet: kt.txt says where it will be."""
        if k in home:
            return at[id(home[k]["topic"])] > at[id(p["topic"])]
        planned = kts.get(k, {}).get("home")
        return planned in order and order.index(planned) > order.index(p["class"])

    for p in every:
        t, line = p["topic"], p["topic"].get("at", {})
        new = [k for k in t.get("kt", ()) if k in kts]
        for k in new:
            planned = kts[k]["home"]
            if home[k] is not p:
                bad(p["path"], line["kt"], f"`{k}` is explained two times: here and {where(home[k], p['class'])}. Keep one. The other page can have `uses: {k}`.")
            elif planned and planned != p["class"] and planned in order:
                bad(p["path"], line["kt"], f"`{k}` belongs to {planned} in kt.txt, but {p['class']} explains it.")
            for n in kts[k]["needs"]:
                if n in kts and early(n, p):
                    bad(p["path"], line["kt"], f"`{k}` needs `{n}`, and that is explained later. Change the order of the pages.")
        if len(new) > A_PAGE:
            bad(p["path"], line["kt"], f"{len(new)} new KTs on one page. {A_PAGE} is the limit: make two pages.")
        for k in t.get("uses", ()):
            if k in new:
                bad(p["path"], line["uses"], f"`{k}` stands in `kt:` and in `uses:`.")
            elif k in kts and early(k, p):
                bad(p["path"], line["uses"], f"`{k}` is explained later. `uses:` is for KTs that the student knows already.")
        for q in t.get("exercise", ()):
            for k in c.questions.get(q, {}).get("kts", ()):
                if k in kts and early(k, p):
                    bad(p["path"], line["exercise"], f"`{q}` asks about `{k}`, and that is explained later.")
    for cid, x in c.classes.items():
        if left := [k for k, kt in kts.items() if kt["home"] == cid and k not in home]:
            bad(x["path"], 1, f"no page explains {', '.join(f'`{k}`' for k in left)}. kt.txt says that this class does.")


def used(c):
    """{source page: [pages of the course]}"""
    out = {}
    for p in pages(c):
        for w in p["topic"].get("from", ()):
            out.setdefault(w, []).append(p)
    return out


def unused(c, module):
    """Source pages of a module that no page of any class uses."""
    there = used(c)
    return [w for w in module["from"] if w not in there]


def _sources(c, bad):
    for m in c.index["modules"]:
        if m["classes"] and all(x["id"] in c.classes for x in m["classes"]) and (left := unused(c, m)):
            bad("3-course/index.md", m["line"], f"{m['id']} is written, but no page uses {ranges(left)}. Write it in `from:` where its content is. "
                "Not needed? Take it out of the module, and say why below `# Not included`.")


# what the script writes

def links(c):
    """Everything about every KT, and every source page with the KTs that come from it."""
    kts, every = active(c), pages(c)
    home, also, out = homes(every), {}, {}
    for p in every:
        for k in p["topic"].get("uses", ()):
            also.setdefault(k, []).append(f"{p['class']}, page {p['nr']}")
    asked = {}
    for q in c.questions.values():
        for i, k in enumerate(q["kts"]):
            asked.setdefault(k, {"questions": [], "mixed_in": []})["mixed_in" if i else "questions"].append(q["id"])
    other = {rel: pairs(kts, rel) for rel in ("vs", "with")}
    for k, x in kts.items():
        p = home.get(k)
        out[k] = {"name": x["name"], "type": x["type"], "class": x["home"], "page": p and p["nr"], "title": p and p["title"], "from": p["topic"].get("from", []) if p else [],
                  "used_again": also.get(k, []), "needs": x["needs"], "needed_by": [n for n in kts if k in kts[n]["needs"]],
                  **{rel: [b if a == k else a for a, b in found if k in (a, b)] for rel, found in other.items()}, **asked.get(k, {"questions": [], "mixed_in": []})}
    sources = {}
    for w, where in used(c).items():
        sources[w] = {"pages": [f"{p['class']}, page {p['nr']}" for p in where], "kts": list(dict.fromkeys(k for p in where for k in p["topic"].get("kt", []))),
                      "questions": [q["id"] for q in c.questions.values() if w in q["from"]]}
    return {"kts": out, "sources": dict(sorted(sources.items(), key=lambda i: list(c.raw).index(i[0]) if i[0] in c.raw else -1))}


def _name(text):
    """A text inside a Mermaid box."""
    return '"' + re.sub(r'[#"<>&\[\]{}|`\\]', lambda m: f"#{ord(m[0])};", text) + '"'


def picture(c):
    """graph.md: one map for every module. What comes from another module has a dashed line around it."""
    texts, kts = json.loads((ASSETS / f"{c.course.get('language') or 'en'}.json").read_text("utf-8")), active(c)
    out = [f"# {c.course.get('name', '')}: {texts['graph_title']}", "", *(f"- {x}" for x in texts["graph_lines"]), ""]
    modules = c.index["modules"] if c.index else [{"id": None, "title": "", "classes": []}]
    nr, up = {k: f"k{i}" for i, k in enumerate(kts, 1)}, above(kts)
    for i, m in enumerate(modules, 1):
        here = [k for k, x in kts.items() if m["id"] is None or (x["home"] or "").startswith(m["id"])]
        if not here:
            continue
        arrows = [(n, k) for k in here for n in kts[k]["needs"] if n in kts and not any(n in up[o] and o not in up[n] for o in kts[k]["needs"] if o != n and o in kts)]
        dotted = [(a, b) for a, b in pairs(kts, "vs") if a in here or b in here]
        thick = [(a, b) for a, b in pairs(kts, "with") if (a in here or b in here) and (a, b) not in arrows and (b, a) not in arrows]
        guests = [k for k in kts if k not in here and any(k in p for p in arrows + dotted + thick)]
        out += [f"## {texts['module']} {i}: {m['title']}" if m["id"] else "", "", "```mermaid", "flowchart LR",
                *(f"  {nr[k]}[{_name(kts[k]['name'])}]" for k in here), *(f"  {nr[k]}([{_name(kts[k]['name'])}]):::before" for k in guests),
                *(f"  {nr[a]} --> {nr[b]}" for a, b in arrows), *(f"  {nr[a]} -.- {nr[b]}" for a, b in dotted), *(f"  {nr[a]} === {nr[b]}" for a, b in thick),
                "  classDef before stroke-dasharray: 5 4", "```", ""]
    return "\n".join(out)


def coverage(c):
    """coverage.md: per class pages, KTs and questions, and per module the source pages that nobody uses."""
    kts, every = active(c), pages(c)
    out = ["# What is there, and what is missing", "", "Made by a script. Change kt.txt, the class files or the questions, not this file.", ""]
    total = [0] * 7
    for m in c.index["modules"] if c.index else ():
        out += [f"## {m['id']} {m['title']}", "", "| Class | Pages | KTs | Easy | Medium | Hard | For exams |", "|---|---|---|---|---|---|---|"]
        for x in m["classes"]:
            mine = [k for k, kt in kts.items() if kt["home"] == x["id"]]
            asked = [q for q in c.questions.values() if q["kts"][0] in mine]
            row = [sum(p["class"] == x["id"] for p in every), len(mine), *(sum(q["level"] == level for q in asked) for level in ("easy", "medium", "hard")), sum(q["exam"] for q in asked)]
            total = [a + b for a, b in zip(total, row)]
            out.append(f"| {x['id'][4:]} {x['title']} | " + " | ".join(str(n or "–") for n in row) + " |")
        left = unused(c, m)
        written = sum(x["id"] in c.classes for x in m["classes"])
        out += ["", f"- Source pages: {len(m['from']) - len(left)} of {len(m['from'])} used" + (f". Not used: {ranges(left)}" if left and written == len(m["classes"]) else
                f". {len(m['classes']) - written} classes are not written yet" if left else ""), ""]
    out += [f"**Together:** {total[0]} pages, {total[1]} KTs, {total[2] + total[3] + total[4]} questions ({total[2]} easy, {total[3]} medium, {total[4]} hard, {total[5]} for exams)", ""]
    return "\n".join(out)


def write(c):
    """Makes the three files again. Returns the names of the files that changed."""
    if not active(c):
        return []
    texts = {"graph.md": picture(c), "coverage.md": coverage(c), "map.json": json.dumps(links(c), ensure_ascii=False, indent=1) + "\n"}
    changed = []
    for name, text in texts.items():
        path = c.folder / "4-knowledge" / name
        if not path.exists() or path.read_text("utf-8", "replace") != text:
            path.write_text(text, "utf-8", newline="\n")
            changed.append(name)
    return changed
