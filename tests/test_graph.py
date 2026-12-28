"""The knowledge map: every mistake shows its line, and the files that a script makes say the same as kt.txt and the pages."""
import json
import random
import re
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts")]
from parts import files, graph, limits                                      # noqa: E402
import test_files                                                           # noqa: E402
from test_files import COURSES, MONEY                                       # noqa: E402

KT = "4-knowledge/kt.txt"
C01, C02, C03 = (f"3-course/M01-interest/{name}.md" for name in ("C01-what-is-interest", "C02-simple-and-compound-interest", "C03-months-and-years"))
LOANS = "3-course/M02-loans/C02-comparing-loans.md"

MISTAKES = [  # file, old text, new text, part of the message, a text on the line of the message (None: the new text)
    (KT, "interest | Interest | concept | percentage |", "interest | Interest | concept | simple-interest |", "a circle: `interest` needs `simple-interest`", None),
    (KT, "compound-interest | Compound interest | concept | simple-interest |", "compound-interest | Compound interest | concept | simple-interest, interest |",
     "needs `interest`, but `simple-interest` needs it already", None),
    (KT, "fees | Fees | fact | loan |", "fees | Fees | fact | real-gain |", "stands later in the course", None),
    (KT, "real-gain | Real gain | concept | inflation, compound-interest |", "real-gain | Real gain | concept | inflation, compound-interest, fees, savings-plan, months-in-years |", "5 KTs. 4 is the limit", None),
    (KT, "fees | Fees |", "fees | Loans |", "`Loans` and `Loan` are the same name", None),
    (KT, "monthly-rate | Monthly and yearly rate |", "monthly-rate | Total with a compound interest |", "are the same name", None),
    (KT, "inflation | Inflation |", "inflation | Everything that happens to prices in one year |", "too long for the map", None),
    (KT, "# M02-C01", "# M02-C07", "M02-C07 is not in the syllabus", "loan | Loan |"),
    (KT, "# M02-C01\n", "# M03-C02\n", "stands after M03-C02", "instalment |"),
    (KT, "# M01-C01\n", "", "stands below no class", "percentage |"),
    (KT, "# M01-C03\n", "", "M01-C03 has no KT. What does the student know", "# id"),
    (C02, "kt: compound-total", "kt: compound-total, compound-interest", "`compound-interest` is explained two times", None),
    (C02, "kt: compound-interest\nuses: simple-interest", "kt: compound-interest\nuses: simple-interest, simple-or-compound", "`simple-or-compound` is explained later", "uses: simple-interest, simple-or"),
    (C02, "uses: starting-amount, interest-rate", "uses: starting-amount, simple-interest", "stands in `kt:` and in `uses:`", None),
    (C02, "kt: compound-interest\n", "kt: compound-interest, time-effect\n", "`time-effect` belongs to M01-C03 in kt.txt, but M01-C02 explains it", None),
    (C02, "kt: simple-interest\n", "kt: simple-interest, simple-total, compound-interest, compound-total\n", "4 new KTs on one page. 3 is the limit", None),
    (C02, "kt: simple-or-compound\n", "uses: compound-interest\n", "no page explains `simple-or-compound`", "---"),
    (C02, "exercise: simple-total-e1", "exercise: compound-interest-e1", "asks about `compound-interest`, and that is explained later", None),
    (LOANS, "from: S01-p17, S03\n", "from: S01-p17\n", None, None)]


class Map(test_files.Folder):
    def test_file_and_line(self):
        folder = self.copy()
        for name, old, new, message, where in MISTAKES:
            with self.subTest(file=name, new=new[:70]):
                path = folder / name
                good = path.read_text("utf-8")
                self.assertGreaterEqual(good.count(old), 1, "the test is old: this text is not in the file")
                text = good.replace(old, new, 1)
                path.write_text(text, "utf-8", newline="")
                c = files.Course(folder)
                found = [(p.file, p.line) for p in limits.of(c) if message and message in p.text]
                path.write_text(good, "utf-8", newline="")
                if message:
                    self.assertIn((name, text[:text.index(where or new.split("\n")[0])].count("\n") + 1), found, "\n".join(map(str, limits.of(c))))
                else:
                    self.assertEqual(limits.of(c), [], "S03 is still used on another page")

    def test_every_source_page_is_used(self):
        folder = self.copy()
        for path in (folder / "3-course/M02-loans").iterdir():
            path.write_text(path.read_text("utf-8").replace("S01-p17, S03", "S01-p17").replace("S03, S01-p17", "S01-p17").replace("S01-p16, S03", "S01-p16"), "utf-8", newline="")
        found = [p for p in limits.of(files.Course(folder)) if "no page uses" in p.text]
        self.assertEqual([(p.file, p.line) for p in found], [("3-course/index.md", 17)])
        self.assertIn("M02 is written, but no page uses S03.", found[0].text)
        (folder / LOANS).unlink()
        self.assertEqual([p for p in limits.of(files.Course(folder)) if "no page uses" in p.text], [], "the module is not finished: nothing to say yet")

    def test_a_large_course_grows_module_by_module(self):
        folder = self.copy()
        self.back(folder)
        text = (MONEY / KT).read_text("utf-8")
        (folder / "4-knowledge").mkdir()
        (folder / KT).write_text(text[:text.index("# M02-C01")], "utf-8")
        self.assertEqual(limits.of(files.Course(folder)), [])

    def test_an_id_never_disappears(self):
        """The answers of the student hang on it."""
        folder = self.copy()
        path = folder / KT
        good = path.read_text("utf-8")
        line = "percentage | Percentage of a value | how-to | | |\n"
        path.write_text(good.replace(line, "").replace("| percentage |", "| |").replace("concept | percentage |", "concept | |"), "utf-8")
        texts = " ".join(p.text for p in limits.of(files.Course(folder)))
        self.assertIn("`percentage` is gone, but the student has answers for it", texts)
        path.write_text(good.replace(line, "").replace("| percentage |", "| |") + "\n# retired\n" + line, "utf-8")
        c = files.Course(folder)
        texts = " ".join(p.text for p in limits.of(c))
        self.assertNotIn("is gone", texts)
        self.assertNotIn("percentage", graph.active(c))
        path.write_text(good.replace(line, "") + "\n# retired\n" + line, "utf-8")
        self.assertIn("`needs` names `percentage`, and this KT is retired", " ".join(p.text for p in limits.of(files.Course(folder))))

    def test_circles(self):
        kts = lambda **needs: {k: {"needs": v.split()} for k, v in needs.items()}
        self.assertEqual(graph.circles(kts(a="", b="a", c="a b")), [])
        self.assertEqual([sorted(w) for w in graph.circles(kts(a="b", b="a", c="a"))], [["a", "b"]])
        self.assertEqual([sorted(w) for w in graph.circles(kts(a="c", b="a", c="b", d="e", e="d", f="d"))], [["a", "b", "c"], ["d", "e"]])
        rnd = random.Random(2)
        for size in range(1, 9):
            for _ in range(60):
                some = {str(i): {"needs": [str(rnd.randrange(size)) for _ in range(rnd.randrange(3))]} for i in range(size)}
                found = graph.circles(some)
                self.assertEqual(bool(found), any(a in graph.above({k: {"needs": [n for n in x["needs"] if n != k]} for k, x in some.items()})[a] for a in some))
                for way in found:
                    self.assertTrue(all(b in some[a]["needs"] for a, b in zip(way, [*way[1:], way[0]])), (some, way))

    def test_same_names(self):
        for a, b, same in (("Las válvulas", "La válvula", True), ("O custo da corte", "Custos da corte", True), ("Loan", "Loans", True), ("Simple interest", "Compound interest", False),
                           ("The", "The the", True), ("Months and years", "Years and months", True), ("Bus", "Bu", False)):
            self.assertEqual(graph.bare(a) == graph.bare(b), same, (a, b))


class Made(test_files.Folder):
    def test_the_samples_are_fresh(self):
        for course in COURSES.iterdir():
            folder = self.copy(course)
            self.assertEqual(graph.write(files.Course(folder)), [], f"run `check --course tests/courses/{course.name}`")

    def test_map_json(self):
        c = files.Course(MONEY)
        d = json.loads((MONEY / "4-knowledge/map.json").read_text("utf-8"))
        self.assertEqual(list(d["kts"]), list(c.kts))
        x = d["kts"]["compound-interest"]
        self.assertEqual((x["class"], x["page"], x["title"], x["needs"], x["vs"], x["with"]), ("M01-C02", 3, "Compound interest", ["simple-interest"], ["simple-interest"], ["same-unit"]))
        self.assertIn("M01-C02, page 5", x["used_again"])
        for k, x in d["kts"].items():
            for other in x["needed_by"]:
                self.assertIn(k, d["kts"][other]["needs"])
            for rel in ("vs", "with"):
                self.assertTrue(all(k in d["kts"][other][rel] for other in x[rel]), "both directions")
            self.assertTrue(all(w in d["sources"] and k in d["sources"][w]["kts"] for w in x["from"]))
            self.assertTrue(all(q.rsplit("-", 1)[0] == k for q in x["questions"]))

    def test_the_picture(self):
        folder = self.copy()
        path = folder / KT
        path.write_text(path.read_text("utf-8").replace("fees | Fees |", 'fees | "Fees" <b> [x] |'), "utf-8")
        c = files.Course(folder)
        text = graph.picture(c)
        blocks = re.findall(r"```mermaid\n(.+?)```", text, re.S)
        self.assertEqual(len(blocks), 3)
        self.assertIn("# Money basics: map of the ideas", text)
        self.assertIn('["#34;Fees#34; #60;b#62; #91;x#93;"]', text, "no sign of a name can break the picture")
        for block in blocks:
            boxes = re.findall(r"^  (k\d+)[\[(]", block, re.M)
            self.assertEqual(len(boxes), len(set(boxes)), "every KT once")
            for a, b in re.findall(r"^  (k\d+) (?:-->|-\.-|===) (k\d+)$", block, re.M):
                self.assertTrue(a in boxes and b in boxes)
        self.assertIn(":::before", blocks[1])
        self.assertNotIn(":::before", re.sub(r"Comparing loans.+", "", blocks[0]))

    def test_coverage(self):
        folder = self.copy()
        text = graph.coverage(files.Course(folder))
        self.assertIn("| C02 Simple and compound interest | 5 | 5 |", text)
        self.assertIn("- Source pages: 16 of 16 used\n", text)
        (folder / C03).unlink()
        self.assertIn("- Source pages: 14 of 16 used. 1 classes are not written yet", graph.coverage(files.Course(folder)))

    def test_without_kts(self):
        folder = self.copy()
        self.back(folder)
        self.assertEqual(graph.write(files.Course(folder)), [])
        self.assertFalse((folder / "4-knowledge").exists())

    def test_speed(self):
        """A course with 250 KTs is checked in a moment."""
        folder = self.copy()
        self.back(folder)
        (folder / "4-knowledge").mkdir()
        rnd = random.Random(1)
        rows = [f"kt-{i} | Idea number {i} of {rnd.random():.6f} | concept | {f'kt-{rnd.randrange(i)}' if i else ''} | |" for i in range(250)]
        (folder / KT).write_text("# M01-C01\n" + "\n".join(rows), "utf-8")
        c = files.Course(folder)
        start = time.time()
        found = limits.of(c)
        self.assertLess(time.time() - start, 3)
        self.assertIn("has 250 KTs. 8 is the limit", found[0].text)
        self.assertEqual(len(graph.write(c)), 3)


if __name__ == "__main__":
    unittest.main()
