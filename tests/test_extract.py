"""`extract`: every file type gives the expected words, the report explains every page, and a second run changes nothing."""
import hashlib
import json
import random
import re
import shutil
import sys
import tempfile
import time
import unicodedata
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts"))
import small                                                                # noqa: E402
from parts import courses, extract, files, office, sources                  # noqa: E402
from parts.setup import package                                             # noqa: E402

COURSES = HERE / "courses"
NAMES = ("money-basics", "el-corazon", "independencia-do-brasil")
needs = lambda *names: unittest.skipUnless(all(map(package, names)), "needs " + ", ".join(names))


class Folder(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="mastery-test-"))
        self.addCleanup(self.clean)

    def clean(self):
        """Every file is closed again. Windows cannot delete an open file, and the student could not move it."""
        for _ in range(10):
            shutil.rmtree(self.folder, ignore_errors=True)
            if not self.folder.exists():
                return
            time.sleep(.1)
        self.fail("still open: " + ", ".join(p.name for p in self.folder.rglob("*") if p.is_file()))

    def file(self, name, data=b""):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path


def read(path):
    return sources.READ[path.suffix.lower()](path)


def lines(path, n=1):
    return read(path)["pages"][n - 1]["lines"]


BODY = (40, 300, 14, "This is a normal line with several words, so the size of the text is clear."), (40, 100, 14, "And this is the last line of the page, far below.")


@needs("pypdfium2")
class Pdf(Folder):
    def pdf(self, *pages, **more):
        return small.pdf(self.folder / "a.pdf", *pages, **more)

    def test_a_page(self):
        got = read(self.pdf([
            (40, 480, 28, "Interest"),
            (40, 440, 14, "Interest is the price of money. It is paid for"), (40, 423, 14, "a time, for example for a year or for a month."),
            (40, 390, 14, "\u2022 The bank pays it"), (60, 373, 14, "\u2022 every month"), (40, 356, 14, "- You pay it"),
            (40, 320, 14, "1,000 \u00d7 1.10"), (118.4, 325, 9, "3"), (127.4, 320, 14, "= 1,331"), (40, 300, 14, "H"), (50, 297, 9, "2"), (55, 300, 14, "O is water")]))
        self.assertEqual(got["unit"], "page")
        p = got["pages"][0]
        self.assertEqual((p["where"], p["title"], p["look"]), ("p1", "Interest", None))
        self.assertEqual(p["lines"], ["Interest is the price of money. It is paid for a time, for example for a year or for a month.",
                                      "- The bank pays it", "  - every month", "- You pay it", "1,000 \u00d7 1.10^3 = 1,331", "H_2O is water"])

    def test_bullets_that_are_drawings(self):
        """Browsers draw the bullets of a list. They are no picture."""
        page = [(40, 480, 28, "List"), *BODY]
        for i in range(8):
            page += [("dot", 44, 263 - 18 * i, 5), (60, 260 - 18 * i, 14, f"Point number {i} of the list")]
        p = read(self.pdf(page))["pages"][0]
        self.assertEqual(sum(x.startswith("- Point number") for x in p["lines"]), 8, p["lines"])
        self.assertIsNone(p["look"])

    def test_words_that_were_cut(self):
        long = "An example with a word at the end of the line that is cut, see the word inter-"
        p = self.pdf([BODY[0], (40, 283, 14, long), (40, 266, 14, "national. A well-known example is the guarda-"), (40, 249, 14, "chuva, and a guarda-chuva keeps its sign.")])
        self.assertIn("the word international. A well-known example", " ".join(lines(p)))
        self.assertIn("is the guarda-chuva, and a guarda-chuva keeps", " ".join(lines(p)))
        known = {"door-to-door", "international", "guarda-chuva", "slow", "motion", "well", "known"}
        for a, b, together in (("a door-", "to-door seller", True), ("a door-to-", "door seller", True), ("inter-", "national", False), ("slow-", "motion pictures", True), ("diz-", "se", True),
                               ("https://example.org/one-", "two-three/four", True), ("www.example.org/a-", "b", True), ("guarda-", "chuva", True), ("conti-", "nental", False)):
            self.assertEqual(sources._hyphen(a, b, known), together, a + b)

    def test_what_belongs_together(self):
        """A sentence over two lines, a list of words with their meaning, and a new line after a full stop."""
        p = self.pdf([BODY[0], (40, 300, 14, "\u2022 Remember: this example is long, so the sentence goes on in the next"), (54, 283, 14, "line - and it ends here."),
                      (40, 240, 14, "Interest: the price of money"), (40, 223, 14, "Period: the time between two payments"), (40, 206, 14, "Rate: a percentage of the money, paid for one"), (40, 189, 14, "period.")])
        self.assertEqual(lines(p)[1:], ["- Remember: this example is long, so the sentence goes on in the next line - and it ends here.",
                                        "Interest: the price of money", "Period: the time between two payments", "Rate: a percentage of the money, paid for one period."])

    def test_a_table_and_code(self):
        p = self.pdf([BODY[0], *((x, 260 - 18 * i, 12, t) for i, row in enumerate((("Year", "Start", "End"), ("1", "1,000", "1,100"), ("2", "1,100", "1,210"))) for x, t in zip((40, 200, 360), row)),
                      (40, 180, 11, "for i in range(3):", "mono"), (66.4, 166, 11, "print(i)", "mono")])
        got = lines(p)
        self.assertEqual(got[1:4], ["Year | Start | End", "1 | 1,000 | 1,100", "2 | 1,100 | 1,210"])
        self.assertEqual(got[4:], ["```", "for i in range(3):", "    print(i)", "```"])

    def test_two_columns(self):
        left = ["The left column has text about one thing. It", "goes on in the next line and it ends here."]
        right = ["The right column is about another thing. It", "must not be mixed with the left column."]
        p = self.pdf([(40, 480, 28, "Columns"), *((40, 440 - 17 * i, 13, t) for i, t in enumerate(left)), *((380, 440 - 17 * i, 13, t) for i, t in enumerate(right))])
        self.assertEqual(lines(p), [" ".join(left), " ".join(right)])

    def test_what_is_on_every_page(self):
        pages = [[(40, 480, 28, f"Topic {n}"), (40, 440, 14, f"The text of page {n} says something about number {n * n}."),
                  (40, 20, 9, f"\u00a9 Evening school \u00b7 page {n}"), (350, 520, 9, str(n)), (600, 250, 9, "Draft"), ("picture", 640, 500, 90, 30, 1)] for n in range(1, 7)]
        got = read(self.pdf(*pages, contents=[("Start", 1), ("Second part", 4)]))
        self.assertEqual([p["lines"] for p in got["pages"]], [[f"The text of page {n} says something about number {n * n}."] for n in range(1, 7)])
        self.assertEqual(sorted(got["removed"]), ["Draft", "page numbers", "\u00a9 Evening school \u00b7 page 1"])
        self.assertEqual({p["look"] for p in got["pages"]}, {None}, "a logo is no picture")
        self.assertEqual(got["contents"], ["p1 Start", "p4 Second part"])

    def test_who_must_be_seen(self):
        text = (40, 480, 28, "A title")
        got = read(self.pdf([text, *BODY, ("picture", 100, 120, 300, 150, 1)], [text, *BODY, *(("box", 50 + 60 * i, 150, 50, 40) for i in range(9))],
                            [("picture", 0, 0, 720, 540, 2)], [], [text, *BODY], [text, *BODY, ("ink",)], [text, *BODY, (40, 250, 14, "x+y=z2", "math")],
                            [text, *BODY, ("note", "Ask about this")]))
        self.assertEqual([p["look"] for p in got["pages"]], ["picture", "picture", "scan", None, None, "picture", "formula", None])
        self.assertIn("- (note) Ask about this", got["pages"][7]["lines"])

    def test_the_same_page_twice(self):
        title = (40, 480, 28, "Steps")
        some = [(40, 440 - 20 * i, 14, f"\u2022 Step {i} of the long way") for i in range(4)]
        got = read(self.pdf([title, *some[:2]], [title, *some[:3]], [title, *some], [(40, 480, 28, "Other"), *BODY], [(40, 480, 28, "Other"), *BODY]))["pages"]
        self.assertEqual([(p.get("more"), p.get("same")) for p in got], [("p3", None), ("p3", None), (None, None), (None, None), (None, "p4")])

    def test_turned_pages(self):
        words = "This page was turned in the scanner, but it has text."
        for page in ([("turned", 300, 40, 14, words)], [("turned", 300, 40, 14, words), ("rotate", 90)]):
            self.assertEqual(lines(self.pdf(page)), [words])

    def test_latex_letters(self):
        """An accent is a sign of its own there. It is printed first, and the letter goes back under it."""
        width = {"a": 556, "c": 500, "e": 556, "u": 556, "i": 222, "A": 667, "E": 667}

        def tex(text, small_steps=True):
            out = []
            for sign, c, rest in re.findall(r"([\u00b4\u02dc\u02c6\u00b8])(.)([^\u00b4\u02dc\u02c6\u00b8]*)|$", "\u00b8c" + text)[:-1]:
                step = (width[c] - 333) / 2
                out += ["c", 500 - step, sign, -step] if sign == "\u00b8" and not small_steps else [-step, sign, 333 + step, c]
                out.append(rest)
            return out[4 if small_steps else 4:]

        said = "A informa\u00b8c\u02dcao est\u00b4a a \u00b4agua. A fic\u00b8c\u02dcao \u00b4e \u00b4util, \u00b4E f\u00b4acil"
        right = "A informa\u00e7\u00e3o est\u00e1 a \u00e1gua. A fic\u00e7\u00e3o \u00e9 \u00fatil, \u00c9 f\u00e1cil"
        self.assertEqual(lines(self.pdf([(40, 300, 12, tex(said))])), [right])
        self.assertEqual(lines(self.pdf([(40, 300, 12, tex(said, False))])), [right])

    def test_latex_accents_far_from_their_letter(self):
        """Some papers print all accents of a line together, before or after the letters. Only the place tells where they belong."""
        right, plain, signs = "A informa\u00e7\u00e3o est\u00e1 na p\u00e1gina, \u00e9 f\u00e1cil", "", []
        for c in unicodedata.normalize("NFD", right):
            if unicodedata.combining(c):
                signs.append((40 + 7.2 * (len(plain) - 1), 300, 12, {"\u0301": "\u00b4", "\u0303": "\u02dc", "\u0327": "\u00b8"}[c], "mono"))
            else:
                plain += c
        line = (40, 300, 12, plain, "mono")
        for page in ([line, *signs], [*signs, line], [*signs[:2], line, *signs[2:]]):
            self.assertEqual(lines(self.pdf(page)), [right])

    def test_a_letter_in_two_pieces(self):
        """Chrome prints the \u00ed of the font Cambria as a letter and an accent, and says of both: this is \u00ed. The next letter stands between them."""
        def two(x, before, after):
            i = x + 6 * len(before)
            return (f"BT /Fmono 10 Tf 1 0 0 1 {x} 300 Tm ({before}) Tj /Span << /ActualText <FEFF00ED> >> BDC /Fpiece 10 Tf 1 0 0 1 {i} 300 Tm (a) Tj 1 0 0 1 {i + 2.7} 300 Tm (b) Tj EMC "
                    f"/Fmono 10 Tf 1 0 0 1 {i + 2.5} 300 Tm ({after[0]}) Tj 6 0 Td ({after[1:]}) Tj ET")

        self.assertEqual(lines(self.pdf([("raw", two(40, "cont", "nua"))])), ["cont\u00ednua"])
        self.assertEqual(lines(self.pdf([("raw", two(40, "a", " vem") + " " + two(100, "f", "sica"))])), ["a\u00ed vem f\u00edsica"])
        accents = [(40, 300, 10, "a\u00ed\u00ed \u00e9\u00e9", "mono"), (40, 288, 10, "a\u00ed\u00ed \u00e9\u00e9", "mono")]        # really two letters, and the same letters in the next line
        self.assertEqual(" ".join(lines(self.pdf(accents))).split(), ["a\u00ed\u00ed", "\u00e9\u00e9"] * 2)

    def test_files_that_cannot_be_read(self):
        good = self.pdf([BODY[0]]).read_bytes()
        for data, reason in ((small.pdf(self.folder / "b.pdf", [BODY[0]], password="secret").read_bytes(), "password"), (b"%PDF-1.4 nothing", "damaged"), (b"", "damaged"),
                             (b"PK\3\4", "damaged"), (good[:300], "damaged")):
            with self.assertRaises(sources.Unreadable) as e:
                read(self.file("c.pdf", data))
            self.assertIn(reason, str(e.exception))


class Word(Folder):
    def docx(self, *body, **more):
        return small.docx(self.folder / "a.docx", *body, **more)

    def test_a_document(self):
        formula = "<m:oMath><m:f><m:num><m:r><m:t>a</m:t></m:r></m:num><m:den><m:r><m:t>b</m:t></m:r></m:den></m:f><m:sSup><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:oMath>"
        got = read(self.docx(
            small.par("Contents 3", "TOC"), small.par("The heart", "H1"), small.par("It beats all day", inside='<w:r><w:footnoteReference w:id="1"/></w:r><w:r><w:t>.</w:t></w:r>'),
            small.par("first", numbers=(1, 0)), small.par("inside", numbers=(1, 1)), small.par("second", numbers=(1, 0)), small.par("a point", numbers=(2, 0)),
            small.par("Parts", bold=True), small.grid([["Side", "Blood"], ["left", small.par("rich") + small.par("in oxygen")]]),
            small.par("Formula:", inside=formula), small.par("10", inside='<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>3</w:t></w:r><w:r><w:t> beats</w:t></w:r>'),
            small.par("old and ", inside="<w:del><w:r><w:delText>gone</w:delText></w:r></w:del><w:ins><w:r><w:t>new</w:t></w:r></w:ins>"),
            small.par("", inside=f"<w:r><mc:AlternateContent {small.NS}><mc:Choice><w:drawing><wps:wsp><wps:txbx><w:txbxContent>{small.par('A box with text')}</w:txbxContent></wps:txbx></wps:wsp></w:drawing></mc:Choice>"
                                 f"<mc:Fallback><w:pict><w:txbxContent>{small.par('A box with text')}</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r>"),
            notes=["About 100,000 times"]))
        self.assertEqual(got["unit"], "")
        p = got["pages"][0]
        self.assertEqual((p["where"], p["title"], p["look"]), ("", "The heart", None))
        self.assertEqual(p["lines"], ["It beats all day.", "(footnote to: It beats all day) About 100,000 times", "1. first", "  1. inside", "2. second", "- a point", "**Parts**",
                                      "| Side | Blood |", "|---|---|", "| left | rich / in oxygen |", "Formula: a/bx^2", "10^3 beats", "old and new", "A box with text"])

    def test_parts_and_pictures(self):
        text = "The heart is a muscle, and it moves the blood through the whole body. " * 7
        got = read(self.docx(*(x for n in range(1, 4) for x in (small.par(f"Part {n}", "H1"), small.par(text + f"Number {n}."), small.par("", inside=small.drawing(f"r{n}", (5, 4) if n < 3 else (1, 1))))), pictures=3))
        self.assertEqual(got["unit"], "part")
        self.assertEqual([(p["where"], p["title"], p["look"], len(p["files"])) for p in got["pages"]],
                         [("p1", "Part 1", "picture", 1), ("p2", "Part 2", "picture", 1), ("p3", "Part 3", None, 0)], "a small picture is a logo")
        long = read(self.docx(small.par("One heading", "H1"), *(small.par(text) for _ in range(12))))
        self.assertEqual([p["title"] for p in long["pages"]], ["One heading", "One heading (2)", "One heading (3)"])
        self.assertTrue(all(100 < sources.words(" ".join(p["lines"])) <= 460 for p in long["pages"]))

    def test_a_chart(self):
        x = '<w:r><w:drawing><wp:inline><a:graphic><a:graphicData><c:chart r:id="c"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
        p = self.docx(small.par("Rain in Lima:", inside=x), parts={"word/charts/chart1.xml": small.CHART}, rels={"c": ("chart", "charts/chart1.xml")})
        self.assertIn('Chart (line) "Rain": Lima: May = 1.5, June = 2', "\n".join(lines(p)))

    def test_files_that_cannot_be_read(self):
        for data, reason in ((b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600, "password"), (b"PK\3\4nothing", "damaged"), (b"Hello", "damaged"), (small.docx(self.folder / "b.docx").read_bytes(), "no text")):
            with self.assertRaises(sources.Unreadable) as e:
                read(self.file("a.docx", data))
            self.assertIn(reason, str(e.exception))


class Slides(Folder):
    def pptx(self, *slides, **more):
        return small.pptx(self.folder / "a.pptx", *slides, **more)

    def test_slides(self):
        s = small.shape
        numbers = '<p:sp><p:nvSpPr><p:nvPr><p:ph idx="1"/></p:nvPr></p:nvSpPr><p:spPr/><p:txBody>' + "".join(
            f'<a:p><a:pPr><a:buAutoNum type="arabicPeriod"/></a:pPr><a:r><a:t>{x}</a:t></a:r></a:p>' for x in ("wash", "cook")) + "</p:txBody></p:sp>"
        cells = "<p:graphicFrame><a:graphic><a:graphicData><a:tbl>" + "".join(
            "<a:tr>" + "".join(f"<a:tc><a:txBody><a:p><a:r><a:t>{c}</a:t></a:r></a:p></a:txBody></a:tc>" for c in row) + "</a:tr>" for row in (("Side", "Blood"), ("left", "rich"))) + "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
        got = read(self.pptx(
            s("The heart", kind="title") + s("Four rooms", (1, "two on each side"), "It beats", kind="body") + s("28/12/2026", kind="dt") + s("7", kind="sldNum"),
            s("Steps", kind="title") + numbers + cells, s("Hidden", kind="title") + s("still here", kind="body"),
            s("The end", kind="title") + s("a free text"), notes={1: "Say it slowly"}, hidden=(3,), order=(4, 1, 2, 3)))
        self.assertEqual(got["unit"], "slide")
        self.assertEqual([(p["where"], p["title"], p["look"], p.get("hidden", False)) for p in got["pages"]],
                         [("p1", "The end", None, False), ("p2", "The heart", None, False), ("p3", "Steps", None, False), ("p4", "Hidden", None, True)])
        self.assertEqual(got["pages"][0]["lines"], ["a free text"])
        self.assertEqual(got["pages"][1]["lines"], ["- Four rooms", "  - two on each side", "- It beats", "Speaker notes:", "- Say it slowly"])
        self.assertEqual(got["pages"][2]["lines"], ["1. wash", "2. cook", "| Side | Blood |", "|---|---|", "| left | rich |"])

    def test_who_must_be_seen(self):
        s, title = small.shape, small.shape("A title", kind="title")
        frame = lambda x: f"<p:graphicFrame><a:graphic><a:graphicData>{x}</a:graphicData></a:graphic></p:graphicFrame>"
        smart = f"<dgm:dataModel {small.NS}><dgm:ptLst>" + "".join(f"<dgm:pt><dgm:t><a:p><a:r><a:t>{x}</a:t></a:r></a:p></dgm:t></dgm:pt>" for x in ("Plan", "Do", "Check")) + "</dgm:ptLst></dgm:dataModel>"
        got = read(self.pptx(title + small.picture("r1"), title + small.picture("r2", (300_000, 300_000)), title + "".join(s(f"box {i}", fill=True) for i in range(6)), small.picture("r1"),
                             title + frame('<c:chart r:id="c"/>'), title + frame('<dgm:relIds r:dm="d"/>'), pictures=2,
                             parts={"ppt/charts/chart1.xml": small.CHART, "ppt/diagrams/data1.xml": smart},
                             rels={5: {"c": ("chart", "../charts/chart1.xml")}, 6: {"d": ("diagramData", "../diagrams/data1.xml")}}))["pages"]
        self.assertEqual([p["look"] for p in got], ["picture", None, "picture", "scan", None, "picture"])
        self.assertEqual(got[4]["lines"], ['- Chart (line) "Rain": Lima: May = 1.5, June = 2'])
        self.assertEqual(got[5]["lines"], ["- Diagram: Plan \u00b7 Do \u00b7 Check"])

    def test_one_damaged_slide(self):
        path = self.pptx(small.shape("One", kind="title"), small.shape("Two", kind="title"))
        import zipfile
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        parts["ppt/slides/slide1.xml"] = parts["ppt/slides/slide1.xml"][:200]
        with zipfile.ZipFile(path, "w") as z:
            for n, data in parts.items():
                z.writestr(n, data)
        got = read(path)["pages"]
        self.assertEqual((got[0]["skip"], got[1]["title"]), ("damaged slide", "Two"))


@needs("openpyxl")
class Sheets(Folder):
    def xlsx(self, **sheets):
        import openpyxl
        book = openpyxl.Workbook()
        book.remove(book.active)
        for name, cells in sheets.items():
            s = book.create_sheet(name)
            for place, value in cells.items():
                form, value = value if isinstance(value, tuple) else (None, value)
                s[place] = value
                if form:
                    s[place].number_format = form
        book.save(self.folder / "a.xlsx")
        return self.folder / "a.xlsx"

    def test_two_tables_and_a_rate(self):
        table = {"D1": "Year", "E1": "Start", "F1": "Interest", "D2": 1, "E2": "=B2", "F2": "=E2*$B$3", "D3": 2, "E3": "=E2+F2", "F3": "=E3*$B$3", "D5": "Total", "F5": "=SUM(F2:F3)"}
        got = read(self.xlsx(Plan={"A1": "Plan", "A2": "Start", "B2": 1000, "A3": "Rate", "B3": ("0%", .1), **table}, Empty={}))
        self.assertEqual((got["unit"], [p["where"] for p in got["pages"]]), ("sheet", ["sheet-Plan", "sheet-Empty"]))
        text = got["pages"][0]["lines"]
        for want in ("Plan", "- Start: 1000", "- Rate: 10%", "| Year | Start | Interest |", "- Formula: Interest = Start * Rate", "- Formula: Start (row 3) = Start (1 row above) + Interest (1 row above)"):
            self.assertIn(want, text)
        self.assertTrue(text[-1].startswith("- Total: "), text)
        self.assertIn("SUM(Interest)", text[-1])
        self.assertEqual(got["pages"][1]["lines"], [])

    def test_values_as_the_student_sees_them(self):
        from datetime import datetime
        got = lines(self.xlsx(A={"A1": "Name", "B1": "When", "C1": "Part", "D1": "Price", "A2": "a|b", "B2": datetime(2026, 12, 7), "C2": ("0.0%", .125), "D2": ("0.00", 12697.34649), "A3": "c", "B3": True, "C3": ("0%", 1), "D3": 3}))
        self.assertEqual(got, ["| Name | When | Part | Price |", "|---|---|---|---|", "| a/b | 2026-12-07 | 12.5% | 12697.35 |", "| c | yes | 100% | 3 |"])

    def test_a_long_table(self):
        cells = {"A1": "Day", "B1": "Steps"} | {f"A{n}": n - 1 for n in range(2, 202)} | {f"B{n}": 10 * n for n in range(2, 202)}
        got = lines(self.xlsx(A=cells))
        self.assertIn("- 190 more rows, 200 in total", got)
        self.assertIn("- Steps: from 20 to 2010, sum 203000", got)
        self.assertLess(len(got), 20)

    def test_csv(self):
        want = ["| Name | Price |", "|---|---|", "| Jos\u00e9 | 1.5 |", "| Ana, Eva | 2 |"]
        for name, data in (("a.csv", 'Name,Price\nJos\u00e9,1.5\n"Ana, Eva",2\n'.encode()), ("b.csv", "Name;Price\r\nJos\u00e9;1,5\r\nAna, Eva;2\r\n".encode("cp1252")),
                           ("c.csv", "\ufeffName\tPrice\nJos\u00e9\t1.5\nAna, Eva\t2".encode("utf-16"))):
            self.assertEqual(lines(self.file(name, data)), want, name)


class Texts(Folder):
    def test_a_text(self):
        got = read(self.file("a.txt", "CHAPTER 1\n\nIn a file with a fixed edge every line is broken at the same place, because the\nnext word did not fit. "
                                      "These lines belong together, and they become one line in\nthe raw content.\n\n- a point\n- a second point\n\nrate: the percentage\nloan: money for a time\n"))
        self.assertEqual((got["unit"], got["pages"][0]["title"]), ("", "CHAPTER 1"))
        self.assertEqual(got["pages"][0]["lines"], [
            "In a file with a fixed edge every line is broken at the same place, because the next word did not fit. These lines belong together, and they become one line in the raw content.",
            "- a point", "- a second point", "rate: the percentage", "loan: money for a time"])

    def test_markdown(self):
        words = "The text of this part has some words, so it is long enough to stand alone. " * 9
        got = read(self.file("a.md", f"# One\n\n{words}\n\n```\n## not a page\n```\n\n## Two\n\n{words}\n"))["pages"]
        self.assertEqual([p["title"] for p in got], ["One", "Two"])
        self.assertIn(" ## not a page", got[0]["lines"], "a line of the student never looks like a new page")

    def test_letters(self):
        for name in ("utf-8", "utf-8-sig", "utf-16", "utf-16-le", "cp1252"):
            self.assertEqual(lines(self.file("a.txt", "A a\u00e7\u00e3o \u00e9 r\u00e1pida.".encode(name))), ["A a\u00e7\u00e3o \u00e9 r\u00e1pida."], name)
        for data in (b"", b" \n\n", bytes(range(256)) * 9):
            with self.assertRaises(sources.Unreadable):
                read(self.file("a.txt", data))


class Language(unittest.TestCase):
    def test_languages(self):
        for text, want in (("Interest is the price of using money for a time. You pay it when you borrow.", "en"), ("La sangre vuelve al coraz\u00f3n por las venas y sale por las arterias.", "es"),
                           ("O rei voltou para Lisboa e deixou o filho no Brasil, que n\u00e3o quis obedecer.", "pt-BR"), ("Le roi est parti avec les bateaux et il ne voulait pas revenir dans son pays.", "fr"),
                           ("1,000 + 100 = 1,100", "?"), ("", "?"), ("https://example.com/das/und/der/die https://example.com/ist/ein", "?")):
            self.assertEqual(extract.language(text), want, text)


# The whole way: 1-sources -> 2-raw-content

class Course(Folder):
    def setUp(self):
        super().setUp()
        self.course = courses.make("A course", self.folder, "school")[0]
        self.sources, self.raw = self.course / "1-sources", self.course / "2-raw-content"

    def run_it(self, look="", big=False):
        out, code = extract.run(self.course, look, big)
        return code, "\n".join(out)

    def notes(self, text):
        (self.raw / "new.md").write_text(text, "utf-8")

    def text(self, name):
        return (self.raw / name).read_text("utf-8")

    def state(self):
        return {p.relative_to(self.raw).as_posix(): hashlib.sha1(p.read_bytes()).hexdigest() for p in self.raw.rglob("*") if p.is_file()}

    def problems(self):
        return [f"{p.file}:{p.line} {p.text}" for p in files.Course(self.course).problems]

    def language(self):
        return json.loads((self.course / "course.json").read_text("utf-8"))["language"]


ENGLISH = "Interest is the price of using money for a time. You pay it when you borrow money, and you get it when you save. It is a percentage of the amount.\n"
SPANISH = "La sangre vuelve al coraz\u00f3n por las venas y sale por las arterias. El lado derecho la env\u00eda a los pulmones y el lado izquierdo la env\u00eda a todo el cuerpo.\n"


class Flow(Course):
    def test_texts(self):
        self.assertEqual(self.run_it(), (1, "There is no file in 1-sources yet."))
        (self.sources / "interest.txt").write_text(ENGLISH, "utf-8")
        (self.sources / "unit 2").mkdir()
        (self.sources / "unit 2/words.txt").write_text("rate, period, loan", "utf-8")
        for name in ("photo.heic", "~$lock.docx", ".hidden.txt", "Thumbs.db"):
            (self.sources / name).write_bytes(b"x")
        code, out = self.run_it()
        self.assertEqual(code, 0)
        self.assertIn("S01 interest.txt: text, English", out)
        self.assertIn("Not read: photo.heic. This type is not known", out)
        self.assertNotIn("lock", out + self.text("report.md"))
        self.assertEqual(self.language(), "en")
        self.assertIn("S02 | unit 2/words.txt | text \u2714 | en", self.text("report.md"), "a short text gets the language of the course")
        self.assertEqual(self.problems(), [])
        before = self.state()
        self.assertEqual(self.run_it()[1].splitlines()[0], "Not read: photo.heic. This type is not known. Ask for a PDF, or a photo as JPG or PNG")
        self.assertEqual(self.state(), before)

    def test_files_that_change(self):
        a, b = self.sources / "a.md", self.sources / "b.txt"
        parts = [f"# Part {n}\n\n{ENGLISH * 4} This is part {n}.\n\n" for n in range(1, 4)]
        a.write_text("".join(parts), "utf-8")
        b.write_text(ENGLISH, "utf-8")
        self.run_it()
        self.notes("## S01-p2\n> Picture: a hand with a coin\n\n## S01-p3 \u00b7 A better title\nask: is this the right year?")
        self.assertIn("2 pages from new.md", self.run_it()[1])
        self.assertFalse((self.raw / "new.md").exists())
        self.assertIn("S01-p2 | text \u2714 | picture \u2714", self.text("report.md"))

        a.write_text(parts[0].replace("This is part 1", "This part is new") + "# Before\n\n" + ENGLISH * 5 + "\n\n" + parts[1] + parts[2], "utf-8")
        code, out = self.run_it()
        self.assertIn("changed: p1 to p2. Moved: p2 is now p3, p3 is now p4", out)
        raw = self.text("S01-part-01.md")
        self.assertIn("This is part 2.\n\n> Picture: a hand with a coin\n", raw)
        self.assertIn("## S01-p4 \u00b7 A better title", raw)
        self.assertIn("S01-p3 | text \u2714 | picture \u2714\nS01-p4 | text \u2714 | ask: is this the right year?", self.text("report.md"))
        self.assertIn("S01-p4: is this the right year?", out)
        self.assertEqual(self.problems(), [])

        a.rename(self.sources / "new name.md")
        self.assertIn("S01 new name.md: this file had the name a.md before", self.run_it()[1])
        self.assertIn("S01 | new name.md | 4 parts | en", self.text("report.md"))
        shutil.copy(b, self.sources / "c.txt")
        self.assertIn("S03 c.txt: the same file as S02", self.run_it()[1])
        b.unlink()
        self.assertIn("S02 b.txt: this file is not in 1-sources any more. Its raw content stays", self.run_it()[1])
        self.assertIn("Interest is the price", self.text("S02.md"))
        self.assertIn("Nothing new", self.run_it()[1])
        self.assertEqual(self.problems(), [])

    def test_mistakes_in_new_md(self):
        (self.sources / "a.txt").write_text(ENGLISH, "utf-8")
        self.run_it()
        self.notes("Hello\n## S01\n> Picture: a coin\n## S07\n> Picture: a cat\n## S01-p9\ntext\n## S01\nlanguage: fr\n## S01\n")
        code, out = self.run_it()
        self.assertEqual(code, 1)
        for want in ("1 page from new.md", "new.md:1  text before the first page", "new.md:4  `S07` is not a source", "new.md:6  `S01-p9` is not in the raw content",
                     "new.md:8  `language: fr` must be en, es or pt-BR", "new.md:10  `S01` is empty"):
            self.assertIn(want, out)
        self.assertEqual(self.text("new.md").splitlines()[0], "## S07", "what is wrong stays, and what is done is gone")
        self.assertIn("> Picture: a coin", self.text("S01.md"))
        (self.raw / "new.md").unlink()
        self.assertEqual(self.problems(), [])

    def test_notes_in_the_raw_file(self):
        """Claude may also write into the raw file itself."""
        if not package("Pillow"):
            self.skipTest("needs Pillow")
        (self.sources / "a.png").write_bytes(small.png(1, (300, 200)))
        self.assertIn("2-raw-content/pictures/look-S01.jpg", self.run_it()[1])
        path = self.raw / "S01.md"
        path.write_text(path.read_text("utf-8").replace("> Picture: not seen yet", "Two loans\n\n> Picture: a board").replace("language: ?", "language: en"), "utf-8")
        self.assertIn("Language of the course: English", self.run_it()[1])
        self.assertIn("S01 | a.png | photo \u2714 | en", self.text("report.md"))
        self.assertEqual(self.run_it()[1], "Nothing new: every file is read.")

    def test_two_languages(self):
        (self.sources / "a.txt").write_text(ENGLISH, "utf-8")
        (self.sources / "b.txt").write_text(SPANISH * 2, "utf-8")
        self.assertIn("Two languages: Spanish (S02), English (S01). Ask the student which one the course uses", self.run_it()[1])
        self.assertIsNone(self.language())
        path = self.course / "course.json"
        path.write_text(path.read_text("utf-8").replace('"language": null', '"language": "es"'), "utf-8")
        self.assertIn("The course is in Spanish. S01 is in English", self.run_it()[1])

    def test_another_language(self):
        (self.sources / "a.txt").write_text("Le roi est parti avec les bateaux et il ne voulait pas revenir dans son pays. Les gens de la ville ont vu les bateaux dans le port, et ils ont pleur\u00e9 avec lui.", "utf-8")
        out = self.run_it()[1]
        self.assertIn("This file is in French. The course can be in English, Spanish or Portuguese. Which one?", out)
        self.assertIsNone(self.language())
        self.assertEqual(self.problems(), [])

    def test_without_the_memory(self):
        """pages.json is gone, or somebody changed it: nothing is lost."""
        (self.sources / "a.txt").write_text(ENGLISH, "utf-8")
        self.run_it()
        self.notes("## S01\n> Picture: a coin")
        self.run_it()
        raw, report = self.text("S01.md"), self.text("report.md")
        for bad in (None, "", "[]", "{}", '{"sources": 3}', '{"sources": {"S01": 5}}', '{"sources": {"S01": {"file": "a.txt", "fingerprint": "x", "marks": []}}}'):
            path = self.raw / "pages.json"
            path.unlink() if bad is None else path.write_text(bad, "utf-8")
            self.run_it()
            self.assertEqual(self.text("S01.md"), raw, bad)
            self.assertEqual(self.text("report.md"), report, bad)


@needs("pypdfium2", "Pillow")
class Pictures(Course):
    def test_the_way_of_a_picture(self):
        title, chart = (40, 480, 28, "A title"), ("picture", 100, 120, 300, 150, 1)
        small.pdf(self.sources / "a.pdf", [title, *BODY, chart], [title, *BODY], [("picture", 0, 0, 720, 540, 2)], [], [title, *BODY, ("picture", 100, 120, 300, 150, 3)])
        code, out = self.run_it()
        self.assertEqual(code, 0)
        self.assertIn("skipped: empty page: p4", out)
        self.assertRegex(out, r"First open form 2 .*\nLook at 2 images")    # the student does not wait for the pictures
        self.assertEqual(sorted(p.name for p in (self.raw / "pictures").iterdir()), ["look-S01-p1+p5.jpg", "look-S01-p3.jpg"])
        self.assertIn("S01-p1 | text \u2714 | picture: later\nS01-p2 | text \u2714\nS01-p3 | picture: later\nS01-p4 | skipped: empty page\nS01-p5 | text \u2714 | picture: later", self.text("report.md"))
        self.assertIn("> Picture: not seen yet", self.text("S01-part-01.md"))
        self.assertEqual(self.problems(), [])
        before = self.state()
        (self.course / "profile.json").write_text("{}", "utf-8")
        code, out = self.run_it()
        self.assertEqual(code, 0)
        self.assertNotIn("message 2", out)
        self.assertEqual(self.state(), before)

        self.notes("## S01-p1\n> Picture: grey squares.\n> They mean nothing.\n\n## S01-p3 \u00b7 A page from a book\nThe words of the book.\n\n## S01-p5\nskipped: only for decoration\n")
        code, out = self.run_it()
        self.assertNotIn("Look at", out)
        self.assertEqual(list((self.raw / "pictures").iterdir()), [])
        raw = self.text("S01-part-01.md")
        self.assertIn("far below.\n\n> Picture: grey squares.\n> They mean nothing.\n", raw)
        self.assertIn("## S01-p3 \u00b7 A page from a book\nThe words of the book.\n", raw)
        self.assertNotIn("not seen yet", raw)
        self.assertIn("S01-p1 | text \u2714 | picture \u2714\nS01-p2 | text \u2714\nS01-p3 | picture \u2714\nS01-p4 | skipped: empty page\nS01-p5 | text \u2714 | skipped: only for decoration", self.text("report.md"))
        self.assertEqual(self.problems(), [])

        self.assertIn("look-S01-p2.jpg", self.run_it("S01-p2")[1], "a page without a picture can be seen, too")
        self.assertIn("look-S01-p2-big-4.jpg", self.run_it("S01-p2", True)[1])
        self.assertIn("No page there has a picture", self.run_it("S01-p1 to S01-p5")[1])
        self.assertIn("`S1` is not a source page", self.run_it("S1")[1])

    def test_a_very_long_file(self):
        pages = [[(40, 480, 28, f"Page {n}"), (40, 300, 14, f"This is the text of page {n}, with the number {n * 7}, and it is about money and time."), ("picture", 100, 120, 300, 150, n)] for n in range(1, 121)]
        small.pdf(self.sources / "a.pdf", *pages, contents=[("Start", 1), ("End", 100)])
        out = self.run_it()[1]
        self.assertIn("120 pages in total. Ask the student which part comes first. The contents are in report.md", out)
        self.assertIn("120 pages have pictures, too many for now. Write the syllabus from the text first.", out)
        self.assertEqual(sorted(p.name for p in self.raw.glob("S01*")), ["S01-part-01.md", "S01-part-02.md", "S01-part-03.md"])
        self.assertIn("# S01 contents: p1 Start \u00b7 p100 End", self.text("report.md"))
        out = self.run_it("S01-p1 to S01-p60")[1]
        self.assertIn("Look at 8 images", out)
        self.assertIn("28 more pages come after these", out)
        self.assertEqual(self.problems(), [])

    def test_a_hidden_slide(self):
        """It is not in the PDF of the student. The other slides must keep their pictures."""
        s, line = small.shape, "This is a normal line with several words, so both files have the same words"
        slides = [s(f"Slide {n}", kind="title") + s(f"{line} {n}", kind="body") + small.picture("r1") for n in (1, 2, 3)]
        small.pptx(self.sources / "a.pptx", *slides, hidden=(2,), pictures=1)
        small.pdf(self.sources / "a.pdf", *([(40, 480, 28, f"Slide {n}"), (40, 300, 14, f"{line} {n}"), ("picture", 100, 100, 300, 150, n)] for n in (1, 3)))
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        report = self.text("report.md")
        self.assertIn("S02-p1 | text \u2714 | picture: later\nS02-p2 | text \u2714 | not readable: the picture, because this slide is hidden and not in the PDF\nS02-p3 | text \u2714 | picture: later", report)
        self.assertIn('"see": {"p3": 2}', self.text("pages.json"))
        self.assertIn("look-S02-p1+p3.jpg", out)
        self.assertEqual(self.problems(), [])

    def test_one_document_as_two_files(self):
        """slides.pptx and slides.pdf: read once, and the PDF shows the pictures."""
        s, body = small.shape, "This is a normal line with several words, so both files have the same words"
        small.pptx(self.sources / "slides.pptx", s("A title", kind="title") + s(body, kind="body") + small.picture("r1"), s("Second", kind="title") + s("Another line", kind="body"), pictures=1)
        small.pdf(self.sources / "slides.pdf", [(40, 480, 28, "A title"), (40, 300, 14, body), ("picture", 100, 100, 300, 150, 1)], [(40, 480, 28, "Second"), (40, 300, 14, "Another line")])
        with mock.patch.object(office, "convert", side_effect=AssertionError("no program is needed")):
            code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("the same content as S02. Its pages show the pictures", out)
        self.assertIn("look-S02-p1.jpg", out)
        self.assertIn("S01 | slides.pdf | skipped: the same content as S02", self.text("report.md"))
        self.assertEqual(self.problems(), [])

    def test_without_a_program(self):
        """No Office and no LibreOffice: the text of the new types is there, the student sends a PDF for the rest."""
        small.pptx(self.sources / "a.pptx", small.shape("A title", kind="title") + small.shape(ENGLISH.strip(), kind="body") + small.picture("r1"), pictures=1)
        (self.sources / "b.ppt").write_bytes(b"\xd0\xcf\x11\xe0" + b"\0" * 600)
        with mock.patch.object(office, "can", return_value=False), mock.patch.object(office, "convert", side_effect=lambda jobs: iter([(f, "PowerPoint is missing") for f, _ in jobs])):
            code, out = self.run_it()
            self.assertEqual(code, 1)
            self.assertIn("S02 b.ppt: this computer has no program for .ppt files. Please save it as PDF", out)
            self.assertIn("Save this file as PDF, too, and put it next to it", out)
            self.assertIn("Interest is the price", self.text("S01-part-01.md"))
            self.assertEqual(self.problems(), [])
            self.assertIn("Nothing new", self.run_it()[1])
            small.pdf(self.sources / "a.pdf", [(40, 480, 28, "A title"), (40, 300, 14, ENGLISH.strip()), ("picture", 100, 100, 300, 150, 1)])
            out = self.run_it()[1]
            self.assertIn("look-S01-p1.jpg", out)
            self.assertNotIn("a.pptx: Save this file as PDF", out)

    def test_a_missing_package(self):
        small.pdf(self.sources / "a.pdf", [BODY[0]])
        with mock.patch.dict(sys.modules, {"pypdfium2": None, "pypdfium2.raw": None}), mock.patch.object(extract, "package", return_value=None):
            code, out = self.run_it()
            self.assertEqual(code, 1)
            self.assertIn("a.pdf: the package pypdfium2 is missing. Run `setup`", out)
        self.assertEqual(self.run_it()[0], 0, "after the installation it is read")
        self.assertIn("This is a normal line", self.text("S01-part-01.md") if (self.raw / "S01-part-01.md").exists() else self.text("S01.md"))


@needs("pypdfium2", "Pillow", "openpyxl")
class Samples(Course):
    """The files of the three sample courses: made with Chrome, PowerPoint, Word and Excel, and photos."""

    def test_every_type_gives_the_expected_words(self):
        for name in NAMES:
            with self.subTest(name):
                shutil.rmtree(self.sources)
                shutil.rmtree(self.raw)
                shutil.copytree(COURSES / name / "1-sources", self.sources)
                (self.sources / "pulso.ppt").unlink(missing_ok=True)        # needs PowerPoint: test_office.py
                with mock.patch.object(office, "can", return_value=False):
                    self.run_it()
                self.assertEqual(self.problems(), [])
                got, want = files.Course(self.course), files.Course(COURSES / name)
                plain = lambda p: [x.rstrip() for x in p["text"].split("\n") if x.strip() and not x.startswith(">")]
                for where, page in want.raw.items():
                    file = next(x["file"] for w, x in want.report.items() if w == where.split("-")[0])
                    if file.endswith((".jpg", ".ppt")):
                        continue
                    here = next(w for w, x in got.report.items() if x["file"] == file) + where[3:]
                    self.assertEqual((got.raw[here]["title"], plain(got.raw[here])), (page["title"], plain(page)), f"{file} {where}")
                    self.assertEqual("picture: later" in got.report[here]["facts"], "picture \u2714" in want.report[where]["facts"], f"{file} {where}")
                    self.assertEqual(got.raw[here]["language"], want.course["language"])

    def test_a_second_run_changes_nothing(self):
        for name in NAMES:
            shutil.rmtree(self.course)
            shutil.copytree(COURSES / name, self.course)
            before = self.state()
            code, out = self.run_it()
            self.assertEqual((code, out.splitlines()[0], self.state() == before), (0, "Nothing new: every file is read.", True), name)

    def test_the_names_in_the_files(self):
        """The files must not show who made them."""
        for path in [p for name in NAMES for p in (COURSES / name / "1-sources").iterdir()]:
            if path.suffix in (".docx", ".pptx", ".xlsx"):
                import zipfile
                with zipfile.ZipFile(path) as z:
                    for part in z.namelist():
                        if part.startswith("docProps/"):
                            self.assertEqual(re.findall(rb"<(?:dc:creator|cp:lastModifiedBy|Company|Manager)>([^<]+)<", z.read(part)), [], f"{path.name} {part}")


class Damage(Folder):
    """Damage in every kind of file: `extract` says what is wrong, and never stops."""

    def change(self, path, part, new):
        """The same file, but one part inside is different."""
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        self.assertIn(part, parts)
        parts[part] = new if isinstance(new, bytes) else new(parts[part].decode()).encode()
        with zipfile.ZipFile(path, "w") as z:
            for name, data in parts.items():
                z.writestr(name, data)
        return path

    def test_one_part_of_an_office_file(self):
        """The rest is still read, and the report says that something can be missing."""
        for part, new in (("word/styles.xml", b"<w:x"), ("word/numbering.xml", b""), ("word/footnotes.xml", b"\0\1\2"), ("word/_rels/document.xml.rels", b"<a></b>"),
                          ("word/styles.xml", lambda t: '<?xml version="1.0" encoding="x"?>' + t)):
            with self.subTest(part=part):
                path = small.docx(self.folder / "a.docx", small.par("A heading", "H1"), small.par("The text"), small.par("a point", numbers=(1, 0)), notes=["a note"])
                got = read(self.change(path, part, new))
                self.assertEqual(got["lost"], [part])
                self.assertIn("The text", " ".join(x for p in got["pages"] for x in p["lines"]))
        slides = [small.shape(f"Slide {n}", kind="title") + small.shape("one", (1, "two"), kind="body") for n in (1, 2, 3)]
        got = read(self.change(small.pptx(self.folder / "a.pptx", *slides), "ppt/slides/slide2.xml", b"<p:sld"))
        self.assertEqual([p.get("skip") for p in got["pages"]], [None, "damaged slide", None])
        got = read(self.change(small.pptx(self.folder / "a.pptx", *slides), "ppt/slides/slide2.xml", lambda t: t.replace('lvl="1"', 'lvl="99999999999"')))
        self.assertEqual(got["pages"][1]["lines"], ["- one", " " * 16 + "- two"])
        for path, part in ((small.docx(self.folder / "b.docx", small.par("x")), "word/document.xml"), (small.pptx(self.folder / "b.pptx", *slides), "ppt/presentation.xml")):
            with self.assertRaises(sources.Unreadable):
                read(self.change(path, part, b"<x"))

    @needs("pypdfium2", "Pillow")
    def test_the_student_hears_about_it(self):
        """Also when a page of a PDF is damaged."""
        folder = self.folder / "course"
        (folder / "1-sources").mkdir(parents=True)
        (folder / "course.json").write_text('{"format": 1}', "utf-8")
        self.change(small.docx(folder / "1-sources" / "a.docx", small.par("The text")), "word/styles.xml", b"<w:x")
        page = [BODY[0], ("picture", 100, 120, 300, 150, 1)]
        path = small.pdf(folder / "1-sources" / "b.pdf", page, [(40, 480, 28, "Another title"), *page[1:]])
        out, code = extract.run(folder)
        self.assertIn("  S01 a.docx: A part inside this file is damaged, so something can be missing. Please send it again, or as PDF", out)
        self.assertIn("S01 | a.docx | text \u2714 | ? | ask: A part inside this file is damaged", (folder / "2-raw-content" / "report.md").read_text("utf-8"))
        self.assertIn("  2-raw-content/pictures/look-S02-p1+p2.jpg", out)
        with mock.patch("pypdfium2.PdfDocument.__getitem__", side_effect=RuntimeError("damaged")):
            for x in (folder / "2-raw-content" / "pictures").iterdir():
                x.unlink()
            out, code = extract.run(folder)
        self.assertIn("Cannot be shown: S02-p1 to S02-p2", " ".join(out))
        self.assertTrue(path.exists())

    @needs("pypdfium2", "Pillow", "openpyxl")
    def test_damaged_files(self):
        rnd = random.Random(5)
        good = [p for name in NAMES for p in sorted((COURSES / name / "1-sources").iterdir()) if p.suffix != ".ppt"]
        for path in good:
            data = path.read_bytes()
            for _ in range(4):
                bad = bytearray(data)
                for _ in range(rnd.randint(1, 30)):
                    bad[rnd.randrange(len(bad))] = rnd.randrange(256)
                if rnd.random() < .3:
                    del bad[rnd.randrange(len(bad)):]
                file = self.file("x" + path.suffix, bytes(bad))
                try:
                    for p in read(file)["pages"]:
                        self.assertTrue(isinstance(p["title"], str) and all(isinstance(x, str) for x in p["lines"]))
                except sources.Unreadable as e:
                    self.assertGreater(len(str(e)), 10)


if __name__ == "__main__":
    unittest.main()
