"""Makes one page with the whole design system: colours, letters, parts, blocks, drawings and screens.

  python dev/design/make.py <file.html>

Everything on it is drawn by the real style, the real scripts and the real engine, with a sample course. So it always shows how the skill looks now.
The page is one file and needs no internet. The words around the parts are in page.html, in Portuguese.
"""
import base64
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL = REPO / "plugin/skills/from-zero-to-hero"
sys.path.insert(0, str(SKILL / "scripts"))
from parts import draw, exam, formula, gym, site                                 # noqa: E402
from parts.files import ASSETS, Course, icons                               # noqa: E402
from parts.study import Study                                               # noqa: E402

COURSE, NOW, LANG = "independencia-do-brasil", datetime(2026, 12, 28, 19), "pt-BR"
DRAWINGS = [  # name, when, the line in a class
    ("boxes", "Uma coisa leva à outra", "boxes | Semente > (água) * Broto > (sol) Planta"),
    ("boxes", "Um caminho fechado", "boxes | Veia > Coração x> (a válvula fecha) Veia"),
    ("timeline", "Datas", "timeline | 1808 :: A corte chega | 1815 :: Reino Unido | * 1822 :: Independência"),
    ("steps", "O que fazer, em ordem", "steps | Ache o pulso | Conte por 30 segundos | * Multiplique por 2"),
    ("cycle", "O que sempre recomeça", "cycle | Mar > Nuvem > Chuva > Rio"),
    ("tree", "Partes e tipos", "tree | Massas > Quebradiça, Folhada, Choux"),
    ("pair", "O que se confunde", "pair | Simples :: sobre o início :: 1.300 | * Compostos :: sobre o novo valor :: 1.331"),
    ("table", "Várias coisas, as mesmas perguntas", "table | Lente :: Forma :: A luz | Convexa :: grossa no meio :: se junta | * Côncava :: fina no meio :: se separa"),
    ("bars", "Quantidades", "bars | início 1.000 | ano 1 1.000 + 100 | ano 2 1.000 + 200 | ano 3 1.000 + 300"),
    ("lines", "O que cresce", "lines | ano :: 0 :: 10 :: 20 :: 30 | Simples :: 1.000 :: 2.000 :: 3.000 :: 4.000 | * Compostos :: 1.000 :: 2.594 :: 6.727 :: 17.449"),
]


def drawing(line):
    kind, *parts = [x.strip() for x in line.split(" | ")]
    return draw.diagram({"kind": kind, "parts": parts}, LANG)


def collect(folder):
    """What the pages would get from the study server."""
    c = Course(folder)
    study, (course, text) = Study(folder, lambda: NOW), site.static(c)
    lessons = {x: site.lesson(c, x, {}) for x in ("M01-C01", "M01-C02")}
    asked = [c.questions[step["q"]["id"]] for x in lessons.values() for step in x["steps"] if step["kind"] == "exercise"]
    return {"course": course, "text": {LANG: text}, "state": study.state(), "result": exam.result(study, "M01-exam1", 1), "gym": gym.show(study, {}), "lessons": lessons,
            "solutions": {q["id"]: {"right": q["right"], "why": q["why"]} for q in asked},
            "drawings": [[name, when, drawing(line)] for name, when, line in DRAWINGS]
            + [["formula", "Uma fórmula", formula.draw("total = início * (1 + taxa)^n")], ["code", "Um programa", draw.code("for dia in semana:\n*     estudar(15)")]]}


def page(data):
    words = (HERE / "page.html").read_text("utf-8")
    script = "\n".join((ASSETS / f"{x}.js").read_text("utf-8").replace("'use strict';\n", "") for x in site.SCRIPTS)
    sprite = "".join(f'<symbol id="i-{k}" viewBox="0 0 24 24">{v.replace(site.EMPTY, "")}</symbol>' for k, v in icons().items() if f"'{k}'" in script + words or k in data["course"]["icons"])
    fonts = "".join(f'@font-face {{ font-family: "{name}"; font-weight: {weights}; src: url("data:font/woff2;base64,{base64.b64encode((ASSETS / f"{file}.woff2").read_bytes()).decode()}") format("woff2"); }}\n'
                    for file, (name, weights) in site.FONTS.items())
    data["version"] = re.search(r'^VERSION = "(.+)"', (SKILL / "scripts" / "mastery.py").read_text("utf-8"), re.M)[1]
    parts = {"/*STYLE*/": fonts + (ASSETS / "style.css").read_text("utf-8"), "/*SCRIPT*/": script, "/*DATA*/": f"const D = {site.js(data)};", "<!--ICONS-->": sprite}
    for mark, value in parts.items():
        assert words.count(mark) == 1, mark
        words = words.replace(mark, value)
    return words


if __name__ == "__main__":
    to = Path(sys.argv[1] if len(sys.argv) > 1 else "design-system.html")
    with tempfile.TemporaryDirectory(prefix="mastery-design-") as home:
        shutil.copytree(REPO / "tests" / "courses" / COURSE, Path(home) / COURSE)
        to.write_text(page(collect(Path(home) / COURSE)), "utf-8", newline="\n")
    print(f"{to}: {to.stat().st_size // 1024} KB")
