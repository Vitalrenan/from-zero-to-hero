"""The drawings: numbers in every language, and a map without boxes on top of each other."""
import random
import re
import sys
import unittest
import xml.dom.minidom
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts"))
from parts import draw, formula                                             # noqa: E402
from parts.files import Course                                              # noqa: E402


class Diagrams(unittest.TestCase):
    def test_numbers(self):
        for lang, text, value in (("en", "1,331.50", 1331.5), ("en", "0.5", .5), ("en", "1.331", 1.331), ("pt-BR", "1.331,50", 1331.5), ("pt-BR", "1.331", 1331),
                                  ("es", "1.331,50", 1331.5), ("es", "1,331.50", 1331.5), ("es", "1.000", 1000), ("es", "1,000", 1000), ("es", "0,5", .5), ("es", "2.5", 2.5)):
            big = draw.style([text], lang)
            self.assertEqual(draw.number(text, big), value, (lang, text))
            self.assertEqual(draw.number(draw.written(value, big, 3), big), value)
        for lang, texts in (("en", ["1.331,50"]), ("pt-BR", ["1,331.50"]), ("es", ["1.331,50", "1,331.50"]), ("en", ["1,33"]), ("en", ["9" * 30])):
            with self.assertRaises(ValueError):
                draw.style(texts, lang)

    def test_bars(self):
        self.assertEqual(draw.bar("year 1 1,000 + 100"), ("year 1", ["1,000", "100"], "", ""))
        self.assertEqual(draw.bar("ano 2 1.100"), ("ano 2", ["1.100"], "", ""))
        self.assertEqual(draw.bar("coffee R$ 1.100"), ("coffee", ["1.100"], "R$ ", ""))
        self.assertEqual(draw.bar("in summer 15%"), ("in summer", ["15"], "", "%"))
        self.assertIn("different units", draw.problem({"kind": "bars", "parts": ["a 5%", "b 5"]}, "en"))
        for lang, parts, sums in (("en", ["a 1,000 + 100"], ["1,100"]), ("pt-BR", ["a 1.000 + 100", "b 2,5"], ["1.100,0", "2,5"]), ("es", ["a 1,000 + 100"], ["1,100"]),
                                  ("es", ["a 1.000 + 100"], ["1.100"]), ("en", ["a 0", "b 0"], ["0", "0"])):
            self.assertEqual(re.findall(r"<b>(.*?)</b>", draw.diagram({"kind": "bars", "parts": parts}, lang)), sums)
        text = draw.diagram({"kind": "bars", "parts": ["a 50", "* b 50 + 50"]}, "en")
        self.assertIn("<b>100</b>", text)
        self.assertIn('class="bar key"', text)
        text = draw.diagram({"kind": "bars", "parts": ["a 1,000 + 100", "b 1,000 + 300"]}, "en")
        self.assertRegex(text, r'class="bars thin".*</b><em>\+100</em><i class="grown" style="--part:0\.0769"></i>', "the number of a thin part stands above it")
        self.assertIn("<em>+300</em></i>", text)

    def test_a_wrong_line(self):
        for kind, parts, text in (("bars", ["no number"], "needs a name and a number"), ("timeline", ["1820"], "needs a time and a text"), ("boxes", ["a > > b"], "empty box"),
                                  ("picture", ["Left atrium"], "needs its number"), ("bars", [], "empty part"), ("bars", ["a 1", ""], "empty part"), ("bars", ["a 1.000,5"], "1,331.50")):
            self.assertIn(text, draw.problem({"kind": kind, "parts": parts}, "en"))
        self.assertIsNone(draw.problem({"kind": "bars", "parts": ["a 1"]}, None), "a course without a language")

    def test_no_code_from_a_text(self):
        bad = "<img src=x onerror=a()>'\"<script"
        shapes = {"illustration": [f"{bad} :: box Test"], "branch": [bad, "A :: B", f"C :: {bad}"],
                  "timeline": [f"{bad} :: {bad}"], "boxes": ["a > (<img src=x) b > <script"], "picture": [f"1 {bad}"], "cycle": ["<img src=x > <script > c"], "steps": [bad, "b"],
                  "table": [f"{bad} :: b", f"{bad} :: 1", "c :: 2"], "tree": ["<script > <img src=x, b"], "pair": [f"{bad} :: a", f"b :: {bad}"],
                  "bars": [f"{bad} 5<b>", "c 6<b>"], "lines": [f"{bad} :: <i> :: 2", f"{bad} :: 1 :: 2"]}
        self.assertEqual(set(shapes), set(draw.KINDS))
        for text in [*(draw.diagram({"kind": k, "parts": v}, "en") for k, v in shapes.items()), draw.code(f"* {bad}\n  {bad}"), formula.draw("a<b> * <img>")]:
            self.assertNotIn("<script", text)
            self.assertNotIn("<img", text)
        self.assertEqual(draw.rich("**a** <b>"), "<b>a</b> &lt;b&gt;")

    def test_all_sample_diagrams(self):
        for folder in (HERE / "courses").iterdir():
            c = Course(folder)
            for x in c.classes.values():
                for d in [t["diagram"] for chapter in x["chapters"] for t in chapter["topics"] if "diagram" in t] + [x["overview"]]:
                    self.assertTrue(draw.diagram(d, c.course["language"]))


class Kinds(unittest.TestCase):
    """The diagrams of step 4: what they draw, and what they say when a line is wrong."""

    def test_good(self):
        go = lambda kind, *parts, lang="en": draw.diagram({"kind": kind, "parts": list(parts)}, lang)
        way = go("boxes", "Bank > (lends) * Shop x> (no money) Bank")
        self.assertEqual(way.count('<li class="box'), 3)
        self.assertIn('<li class="to">lends</li><li class="box key">Shop</li><li class="to shut">no money</li>', way)
        self.assertEqual(go("boxes", "a > b", "c > d").count("<ol"), 2, "every part is a line")
        for n in range(3, 7):
            ring = go("cycle", " > ".join("abcdef"[:n]))
            self.assertEqual((ring.count("<li"), ring.count("rotate(")), (n, n), "one arrow for every station")
        self.assertEqual(go("steps", "a", "* b").count("step key"), 1)
        table = go("table", "Valve :: Price", "* Left :: 1,000", "Right :: 20%")
        self.assertEqual((table.count("<tr"), table.count("class=num"), table.count("row key")), (3, 3, 1))
        self.assertEqual(go("tree", "A > * B, C", "B > D").count("<ul"), 3)
        self.assertEqual(go("pair", "A :: 1 :: 2", "B :: 3 :: 4").count("<section"), 2)
        curve = go("lines", "year :: 0 :: 10 :: 30", "Simple :: 1.000 :: 2.000 :: 4.000", "* Compound :: 1.000 :: 2.594 :: 17.449", lang="pt-BR")
        self.assertIn("left:33.33%", curve, "10 of 30 years is a third of the way")
        self.assertIn("20.000", curve)
        self.assertEqual(go("lines", "day :: Mon :: Tue :: Wed", "Sales :: 1 :: 2 :: 3").count("left:50.00%"), 1, "words have the same space")

    def test_messages(self):
        for kind, parts, message in (("cycle", ["a > b"], "3 to 6 stations"), ("cycle", ["a > (by) b > c"], "have no text"), ("boxes", ["a x> b"], "needs its reason"),
                                     ("boxes", ["a > > b"], "empty box"), ("steps", ["a"], "It needs 2 to 7"), ("table", ["a :: b", "c :: d"], "has 2 rows"),
                                     ("table", ["a :: b", "c", "d :: e"], "`c` needs 2 cells"), ("table", ["a", "b", "c"], "has 1 cells"), ("tree", ["a > b", "c > d"], "`c` is not in the tree yet"),
                                     ("tree", ["a > b, b"], "`b` stands twice"), ("tree", ["a > b", "b > c", "c > d", "d > e"], "4 levels"), ("pair", ["a :: b"], "It needs 2 or 3"),
                                     ("lines", ["year :: 1 :: 2", *["a :: 1 :: 2"] * 4], "It needs 1 to 3"), ("lines", ["year :: 1 :: 2", "a :: 1"], "needs 3 cells"),
                                     ("lines", ["year :: 1 :: 2", "a :: 1 :: two"], "is not written like the other numbers"), ("picture", ["Left atrium"], "needs its number")):
            self.assertIn(message, draw.problem({"kind": kind, "parts": parts}, "en") or "", (kind, parts))

    def test_ticks(self):
        for top, want in ((17449, [0, 5000, 10000, 15000, 20000]), (1, [0, .25, .5, .75, 1]), (0, [0, 1]), (4, [0, 1, 2, 3, 4])):
            self.assertEqual(draw.ticks(top), want)
        for top in (.003, 7, 99, 101, 1234567):
            marks = draw.ticks(top)
            self.assertTrue(marks[-1] >= top * .999 and 3 <= len(marks) <= 6, marks)

    def test_broad(self):
        for want, kind, *parts in ((True, "timeline", "a :: b"), (False, "table", "a :: b", "c :: d", "e :: f"), (True, "table", "a :: b :: c :: d", "1 :: 2 :: 3 :: 4"),
                                   (False, "tree", "a > b"), (True, "tree", "a > b", "b > c"), (False, "pair", "a :: b", "c :: d"), (False, "cycle", "a > b > c")):
            self.assertEqual(draw.broad({"kind": kind, "parts": parts}), want, (kind, parts))


class Formulas(unittest.TestCase):
    def test_good(self):
        for text, parts in (("total = start * (1 + rate)^n", ("<msup>", "<mo>×</mo>")), ("(a + b) / (c + d)", ("<mfrac>",)), ("sqrt(x) + root(3)(8)", ("<msqrt>", "<mroot>")),
                            ("sum_(i=1)^n x_i", ("<munderover>", "<msub>")), ("6 CO_2 + 6 H_2O -> C_6H_12O_6 + 6 O_2", ("<msub>", "→")), ("Ca^2+", ("<msup>",)),
                            ("Delta t <= 5", ("Δ", "≤")), ("1,000 * 1.10^3 = 1,331", ("1,331", "<msup>"))):
            got = formula.draw(text)
            xml.dom.minidom.parseString(re.sub(r"&(?!amp;|lt;|gt;|quot;|#)\w+;", "", got))
            for part in parts:
                self.assertIn(part, got, text)
            self.assertIsNone(formula.problem(text), text)

    def test_a_bracket_is_as_tall_as_its_content(self):
        """A bracket grows with its row. So every pair needs a row of its own: a fraction beside it must not make it taller."""
        for text, pairs in (("f'(a) = lim_(h -> 0) (f(a + h) - f(a))/h", 3), ("F(b) - F(a) = 1/2", 2), ("(a/b)^2 + (c + d)_1", 2), ("[a, (b + c)]/2 + {x}", 2)):
            page = xml.dom.minidom.parseString(formula.draw(text))
            left = [x for x in page.getElementsByTagName("mo") if x.firstChild.data in formula.OPEN]
            self.assertEqual(len(left), pairs, text)
            for x in left:
                self.assertIs(x.parentNode.firstChild, x, text)
                self.assertEqual(x.parentNode.lastChild.firstChild.data, formula.CLOSE[formula.OPEN.index(x.firstChild.data)], text)

    def test_messages(self):
        for text in ("(a + b", "a + b)", "", "a /", "/ b", "a |"):
            self.assertTrue(formula.problem(text), text)


class Map(unittest.TestCase):
    def test_boxes_never_touch(self):
        rnd = random.Random(1)
        for size in list(range(12)) * 12 + [40, 60]:
            ids = [f"k{i}" for i in range(size)]
            needs = {k: [rnd.choice(ids if rnd.random() < .05 else ids[:i] or [k]) for _ in range(rnd.randint(0, 3))] for i, k in enumerate(ids)}
            p = draw.layout(ids, needs)
            self.assertEqual(set(p["at"]), set(ids))
            for i, (x, y) in enumerate(p["at"].values()):
                self.assertTrue(-.01 <= y and y + draw.BOX_H <= p["height"] + .01 and x + draw.BOX_W <= p["width"])
                for a, b in list(p["at"].values())[:i]:
                    self.assertTrue(abs(a - x) >= draw.BOX_W + draw.GAP_X - .01 or abs(b - y) >= draw.BOX_H + draw.GAP_Y - .01)
            for a, b, _ in p["lines"]:
                self.assertLess(p["at"][a][0], p["at"][b][0], "the base is always on the left")

    def test_groups_stand_beside_each_other(self):
        """Ideas without a connection drifted apart, and the map had a hole of 600 pixels."""
        base = {"b": "a", "c": "a", "d": "a", "e": "b", "f": "bc", "g": "c", "h": "b", "l": "ijk", "m": "ko"}
        p = draw.layout("abcdefghijklmnopqrs", {k: list(v) for k, v in base.items()})
        self.assertLessEqual(p["width"], draw.ROOM)
        self.assertLess(p["height"], 520)
        self.assertEqual(p["at"]["a"][0], 0)
        tops = sorted(y for _, y in p["at"].values())
        self.assertLess(max(b - a for a, b in zip(tops, tops[1:])), draw.BOX_H + 3 * draw.GAP_Y, "no hole")
        one = draw.layout("ab", {})
        self.assertEqual((one["width"], one["height"]), (2 * draw.BOX_W + draw.APART, draw.BOX_H))

    def test_long_way_says_it_already(self):
        """a > b > c: the line a > c would say nothing new."""
        p = draw.layout("abc", {"b": ["a"], "c": ["a", "b"]})
        self.assertEqual({(a, b) for a, b, _ in p["lines"]}, {("a", "b"), ("b", "c")})

    def test_sample_courses(self):
        for folder in (HERE / "courses").iterdir():
            c = Course(folder)
            svg = draw.graph(c.kts, {k: x["needs"] for k, x in c.kts.items()}, {k: x["name"] for k, x in c.kts.items()})
            self.assertEqual(len(xml.dom.minidom.parseString(svg).getElementsByTagName("rect")), 25)

    def test_bold_is_not_important(self):
        self.assertEqual([draw.marked(x) for x in ("* a", "*a", "**a** b", "* **a** b")], [(" key", "a"), (" key", "a"), ("", "**a** b"), (" key", "**a** b")])

    def test_two_lines(self):
        self.assertEqual(draw.two_lines("Interest"), ["Interest"])
        self.assertEqual(draw.two_lines("Total with compound interest"), ["Total with", "compound interest"])
        self.assertEqual(draw.two_lines("A chegada em 1808"), ["A chegada em 1808"], "it just fits")
        self.assertEqual(draw.two_lines("Abertura dos portos"), ["Abertura", "dos portos"])
        self.assertEqual(draw.two_lines("Válvulas pulmonar y aórtica"), ["Válvulas pulmonar", "y aórtica"])
        self.assertAlmostEqual(draw.wide("ação"), draw.wide("acao"))
        for name in ("Internationalization and electroencephalography of everything", "W" * 40, "", "…", "a" * 200 + " b"):
            self.assertTrue(all(draw.wide(x) <= draw.BOX_W - 8 for x in draw.two_lines(name)), name)


if __name__ == "__main__":
    unittest.main()
