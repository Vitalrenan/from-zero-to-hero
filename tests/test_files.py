"""Every reader: good files give no problem, a mistake shows the file and the line, and nothing ever crashes."""
import json
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts"))
from parts import files, graph, limits, show                                # noqa: E402
from parts.courses import status                                            # noqa: E402

COURSES = HERE / "courses"
MONEY = COURSES / "money-basics"
CLASS = "3-course/M01-interest/C02-simple-and-compound-interest.md"
RAW = "2-raw-content/S01-part-01.md"

MISTAKES = [  # file, old text, new text, part of the message. The problem must be on the line of the new text
    ("course.json", '"goal": "exam"', '"goal": "exams"', "must be one of"),
    ("course.json", '"language": "en"', '"language": "fr"', "en, es or pt-BR"),
    ("course.json", '"2027-03-14"', '"2027-02-30"', "must be a day"),
    ("course.json", '"minutes_a_day": 20', '"minutes_a_day": 25', "10, 20 or 30"),
    ("course.json", '"port": 8770', '"prot": 8770', "Did you mean `port`?"),
    ("profile.json", '"theme": "Formula 1"', '"theme": "Formula One"', "Did you mean `Formula 1`?"),
    ("profile.json", '"career": ["business owner"]', '"career": ["a", "b", "c"]', "Keep 2 at most"),
    ("profile.json", '{"name": "cooking", "level": "deep"}', '{"name": "cooking", "level": "a lot"}', None),
    (RAW, "## S01-p3 ·", "## S01-p2 ·", "appears twice"),
    (RAW, "## S01-p3 ·", "## p3 ·", "is not a page of this source"),
    ("2-raw-content/report.md", "S01-p5 | text ✔", "S01-p5 | txt", "`txt` is not known"),
    ("2-raw-content/report.md", "S01 | money-basics.pdf | 20 pages", "S01 | money-basics.pdf | 21 pages", "S01 has 21 pages, but the report explains 20"),
    ("2-raw-content/report.md", "S01-p20 | skipped: empty page", "S01-p20 | text ✔", "`S01-p20` is not in the raw content"),
    ("3-course/index.md", "- C02 | Simple and", "- C05 | Simple and", "the next number is C02"),
    ("3-course/index.md", "- C01 | A savings plan | 12 min", "- C01 | A savings plan | long", "is not a time"),
    ("3-course/index.md", "| S01-p1 to S01-p14", "| page 1 to 14", "is not a source page"),
    ("3-course/index.md", "| S01-p15 to S01-p17", "| S01-p15 to S01-p99", "is not in the raw content"),
    ("3-course/index.md", "| S01-p15 to S01-p17", "| S01-p15 to S01-p179999999", "is not a source page"),
    ("3-course/index.md", "| S01-p15 to S01-p17", "| S01-p15 to S01-p170000", "is not a source page"),
    ("3-course/journey.md", "theme: Formula 1", "theme: Formula 1 | Grand Prix | Practice", "theme: Music"),
    ("3-course/journey.md", "M02-C01 |", "M02-C07 |", "is not in the syllabus"),
    ("3-course/journey.md", "icons: steering-wheel", "icons: steering-whel", "Did you mean `steering-wheel`?"),
    (CLASS, "kt: compound-interest", "kt: compound-intrest", "Did you mean `compound-interest`?"),
    (CLASS, "idea: You", "ideea: You", "Did you mean `idea`?"),
    (CLASS, "diagram: bars", "diagram: bar", "Did you mean `bars`?"),
    (CLASS, "| year 1 1,000 + 100 |", "| year 1 a lot |", "`year 1 a lot` needs a name and a number"),
    (CLASS, "overview: boxes", "overview: box", "Did you mean `boxes`?"),
    (CLASS, "from: S01-p12,", "from: S09-p12,", "is not in the raw content"),
    (CLASS, "exercise: compound-interest-e1", "exercise: compound-interest-e9", "is not in the questions"),
    (CLASS, "world: Formula 1 | A racing", "world: A racing", "looks like `world:"),
    (CLASS, "formula: total = start + periods * interest", "formula: total = (start + periods * interest", "a bracket is open: `)` is missing"),
    ("4-knowledge/kt.txt", "# M01-C02", "# M1-C2", "a class looks like `# M01-C02`"),
    ("4-knowledge/kt.txt", "interest | Interest | concept | percentage | |", "interest | Interest | concept | percentage", "It needs 6"),
    ("4-knowledge/kt.txt", "period | Period | fact", "period | Period | facts", "Did you mean `fact`?"),
    ("4-knowledge/kt.txt", "loan | Loan | concept | interest", "loan | Loan | concept | intrest", "Did you mean `interest`?"),
    ("4-knowledge/kt.txt", "fees | Fees", "loan | Fees", "appears twice (first in line 20)"),
    ("4-knowledge/compare.txt", "differs: Paid on | the starting amount |", "differs: Paid on the starting amount |", "looks like `differs:"),
    ("4-knowledge/compare.txt", "simple-interest vs compound-interest", "simple-interest vs compound", "is not in kt.txt"),
    ("5-questions/M01.txt", "id: compound-interest-m1 | medium | apply", "id: compound-interest-m1 | hard | apply", "the level is hard"),
    ("5-questions/M01.txt", "id: compound-interest-e1 | easy | understand", "id: compound-interest-e1 | easy | evaluate", "does not fit easy"),
    ("5-questions/M01.txt", "+ 1,331\n- simple-interest | 1,300", "- self | 1,331\n- simple-interest | 1,300", None),
    ("5-questions/M01.txt", "- simple-interest | 1,300", "- 1,300", "names the KT behind the error"),
    ("5-questions/M01.txt", "# percentage\n\n", "", "stands under no KT. Write the KT above its questions: `# percentage`"),
    ("5-questions/M01.txt", "- simple-interest | 1,300", "- simple-intrest | 1,300", "Did you mean `simple-interest`?"),
    ("5-questions/M01.txt", "calc: 1000 * 1.10 ** 3 = 1331", "calc: 1000 * 1.10 ** 3 = 1330", "the result is 1331, not 1330"),
    ("5-questions/M01.txt", "calc: 500 * 1.02 ** 2 = 520.2", "calc: open('x') = 520.2", "only numbers"),
    ("5-questions/exams.txt", "part: percentage-m4,", "part: percentage-m7,", "is not in the questions"),
    ("5-questions/exams.txt", "| module | M01 |", "| modul | M01 |", "Kinds: module"),
    ("progress/history.jsonl", '"type":"page","topic":"interest"', '"type":"page","topik":"interest"', "missing or wrong: topic"),
    ("progress/marks.jsonl", '"why":"not clear"', '"why":"bored"', "missing or wrong: why"),
    ("progress/open-exam.json", '"part": 2', '"part": "2"', "looks like"),
    ("progress/blocks.jsonl", '"planned":300', '"planned":301', "missing or wrong: planned"),
    ("progress/open-block.json", '"id"', '"name"', "missing or wrong: id")]

READERS = [(r"course.json", files.read_course), ("profile.json", files.read_profile), ("report.md", files.read_report),
           ("2-raw-content/S", files.read_raw), ("index.md", files.read_index), ("journey.md", files.read_journey), ("/C0", files.read_class),
           ("kt.txt", files.read_kts), ("compare.txt", files.read_compare), ("exams.txt", files.read_exams), ("5-questions/M", files.read_questions),
           ("history.jsonl", files.read_history), ("marks.jsonl", files.read_marks), ("open-exam.json", files.read_open_exam),
           ("blocks.jsonl", files.read_blocks), ("open-block.json", files.read_open_block)]


def texts(folder):
    """The files that Claude writes. The files of the student and those that a script makes have their own tests."""
    made = ("pages.json", *graph.FILES)
    return sorted(p for p in folder.rglob("*") if p.is_file() and "1-sources" not in p.parts and "pictures" not in p.parts and p.name not in made)


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="mastery-test-"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def copy(self, course=MONEY):
        to = self.folder / course.name
        shutil.copytree(course, to, dirs_exist_ok=True)
        return to

    def back(self, folder, *more):
        """As if nothing was written after the journey."""
        for path in [*folder.glob("3-course/M*"), *(folder / name for name in ("4-knowledge", "5-questions", "progress", *more))]:
            shutil.rmtree(path) if path.is_dir() else path.unlink()


class Good(unittest.TestCase):
    def test_the_sample_courses(self):
        for folder in sorted(COURSES.iterdir()):
            with self.subTest(course=folder.name):
                c = files.Course(folder)
                self.assertEqual(c.problems, [])
                self.assertEqual((len(c.index["modules"]), len(c.classes_in_order()), len(c.kts)), (3, 7, 25))

    def test_every_format_is_in_the_samples(self):
        all_files = [p.as_posix() for p in texts(COURSES)]
        for name, _ in READERS:
            self.assertTrue(any(name in p for p in all_files), name)

    def test_what_is_read(self):
        c = files.Course(MONEY)
        page = c.classes["M01-C02"]["chapters"][1]["topics"][0]
        self.assertEqual(page["kt"], ["compound-interest"])
        self.assertEqual(page["diagram"]["parts"][-1], "year 3 1,210 + 121")
        self.assertEqual(page["world"]["name"], "Formula 1")
        q = c.questions["compound-interest-h1"]
        self.assertEqual((q["level"], q["kts"], q["wrong"][1]["kt"]), ("hard", ["compound-interest", "same-unit", "simple-interest"], "same-unit"))
        self.assertIn("month. Which loan is the cheapest?", q["q"])
        self.assertEqual(c.questions["compound-interest-m2"]["near"], .05)
        self.assertEqual(c.index["modules"][0]["from"][-3:], ["S01-p14", "S02-sheet-Savings", "S04"])
        self.assertEqual(c.index["goals"][1], {"text": "Calculate how savings grow", "line": 10})
        self.assertEqual(c.journey["where"], {"theme": 1, "goal": 2, "icons": 3})
        self.assertEqual(c.kts["same-unit"]["with"], ["compound-interest"])
        self.assertEqual((c.kts["same-unit"]["home"], c.kts["percentage"]["home"]), ("M01-C03", "M01-C01"))
        self.assertEqual(files.void_answers([{"id": "a-m1", "at": "x", "void": True}, {"id": "b-m1", "at": "x", "void": False}]), {"a-m1": "x"})

    def test_calculate(self):
        for text, want in (("1000 * 1.10 ** 3", 1331), ("10000 + 24 * 100", 12400), ("-(2 - 5) / 2", 1.5)):
            self.assertAlmostEqual(files.calculate(text), want)
        for text in ("__import__('os')", "a + 1", "9 ** 9 ** 9", "[1]", "1 if 1 else 2"):
            with self.assertRaises((ValueError, SyntaxError)):
                files.calculate(text)


class Texts(Folder):
    """The fixed texts of the pages."""
    ASSETS = HERE.parent / "plugin/skills/from-zero-to-hero" / "assets"

    def test_three_languages(self):
        problems = []
        texts = files.read_texts(self.ASSETS, problems)
        self.assertEqual(problems, [])
        self.assertEqual([len(x) for x in texts.values()], [len(texts["en"])] * 3)
        for lang, words in texts.items():
            for k, v in words.items():
                if k.endswith("_1"):
                    self.assertIn(k[:-2], words, "a text for one needs a text for many")
                if lang != "en" and isinstance(v, str) and len(v) > 12 and "{" not in v:
                    self.assertNotEqual(v, texts["en"][k], f"{lang}: `{k}` is still English")

    def test_a_mistake(self):
        for lang in files.LANGUAGES:
            shutil.copy(self.ASSETS / f"{lang}.json", self.folder)
        path = self.folder / "es.json"
        text = path.read_text("utf-8").replace('"{n} preguntas"', '"{x} preguntas"').replace('"close":', '"klose":')
        path.write_text(text, "utf-8")
        problems = []
        files.read_texts(self.folder, problems)
        found = {(p.file, p.text.split("`")[1]) for p in problems}
        self.assertEqual(found, {("es.json", "questions"), ("es.json", "klose"), ("es.json", "close")})


class Mistakes(Folder):
    def test_file_and_line(self):
        folder = self.copy()
        for name, old, new, message in MISTAKES:
            with self.subTest(file=name, new=new):
                path = folder / name
                good = path.read_bytes()
                text = good.decode()
                self.assertGreaterEqual(text.count(old), 1, "the test is old: this text is not in the file")
                path.write_bytes(text.replace(old, new, 1).encode())
                want = text[:text.index(old)].count("\n") + 1
                found = files.Course(folder).problems
                path.write_bytes(good)
                self.assertTrue(found, "nothing was found")
                self.assertTrue(all(p.file and type(p.line) is int for p in found))
                if message:
                    hits = [p for p in found if p.file == name and p.line == want and message in p.text]
                    self.assertTrue(hits, f"expected {name}:{want} with `{message}`, but got:\n" + "\n".join(f"{p.file}:{p.line} {p.text}" for p in found))
                else:
                    self.assertTrue(any(p.file == name and abs(p.line - want) <= 4 for p in found), found)

    def test_questions_under_no_kt(self):
        """Without the lines `# KT` there is one message for every KT, at its first question. No other message comes from it."""
        path = self.copy() / "5-questions/M01.txt"
        good = path.read_text("utf-8").split("\n")
        names = [x[2:].split(" |")[0] for x in good if x.startswith("# ")]
        lines = [x for x in good if not x.startswith("# ")]
        path.write_text("\n".join(lines), "utf-8", newline="")
        course = files.Course(path.parents[1])
        self.assertGreater(len(names), 5)
        self.assertEqual([p.text.split("`# ")[1] for p in course.problems], [f"{x}`." for x in names])
        self.assertTrue(all(lines[p.line - 1].startswith("id: ") for p in course.problems))
        self.assertEqual({q["kts"][0] for x, q in course.questions.items() if x.startswith("percentage-")}, {"percentage"})

    def test_the_same_option_twice(self):
        """CO is not Co, F(b) is not f(b), and true is not True. Only the same text is the same option."""
        path = self.copy() / "5-questions/M01.txt"
        good, options = path.read_text("utf-8"), "+ 1,331\n- simple-interest | 1,300"
        self.assertIn(options, good)
        for right, wrong, same in (("F(b) - F(a)", "f(b) - f(a)", False), ("CO", "Co", False), ("1,331", "1,331", True), ("the  same words", "the same words", True)):
            path.write_text(good.replace(options, f"+ {right}\n- simple-interest | {wrong}", 1), "utf-8", newline="")
            found = [p.text for p in files.Course(path.parents[1]).problems]
            self.assertEqual(any("the same option twice" in x for x in found), same, (right, wrong, found))

    def test_broken_files(self):
        folder = self.copy()
        for name, text, line, message in (
                ("course.json", b'{\n "format": 1,\n "name" "x"\n}', 3, "is not valid JSON"),
                ("4-knowledge/kt.txt", "a | A | fact | | |\nb | Prova de não | fact | | |".encode("latin-1"), 2, "UTF-8"),
                ("progress/history.jsonl", b'{"at":"2026-12-07T19:06:00","type":"page","topic":"a","seconds":16,"expected":24}\n{"at":', 2, "is not valid JSON"),
                (CLASS, b"# No block\n", 1, "must start with a line `---`"),
                ("5-questions/M01.txt", b"\n\n", None, None)):
            with self.subTest(file=name):
                path = folder / name
                good = path.read_bytes()
                path.write_bytes(text)
                found = [(p.file, p.line) for p in files.Course(folder).problems if message is None or message in p.text]
                path.write_bytes(good)
                if message:
                    self.assertIn((name, line), found)


def strange(test, name, part):
    """Claude or the student writes these two files by hand. A wrong type is a problem with its line, and nothing stops."""
    folder = test.copy()
    path = folder / name
    good = json.loads(path.read_text("utf-8"))
    for key in list(good)[part::2]:
        for value in (None, [], {}, [20], [None], {"a": 1}, "", "x", -1, 1.5, True, 10 ** 30, "2027-02-30"):
            with test.subTest(file=name, key=key, value=value):
                path.write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in (good | {key: value}).items()) + "\n}", "utf-8")
                c = files.Course(folder)
                limits.of(c)
                test.assertTrue(status(folder) and show.room(c))
                if value == {"a": 1}:
                    test.assertTrue([p for p in c.problems if p.file == name and p.line == list(good).index(key) + 2], "a problem on this line")


class ValuesA(Folder):                                                      # three classes, so they run side by side
    def test_course(self):
        strange(self, "course.json", 0)


class ValuesB(Folder):
    def test_course(self):
        strange(self, "course.json", 1)


class ValuesC(Folder):
    def test_profile(self):
        strange(self, "profile.json", 0)
        strange(self, "profile.json", 1)


class Good(Folder):
    def test_windows_files(self):
        """Notepad may write a mark at the start and other line ends. This is no mistake."""
        folder = self.copy()
        for path in texts(folder):
            path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(files.Course(folder).problems, [])

    def test_empty_course(self):
        (self.folder / "course.json").write_text((MONEY / "course.json").read_text("utf-8"), "utf-8")
        self.assertEqual(files.Course(self.folder).problems, [])


class Anything(Folder):
    """Random damage: the readers complain, but never crash."""
    BITS = ("|", "\n", "::", "# ", "## ", "- ", "---\n", "id: ", "kt: ", "{", "}", '"', "null", "[]", "99", "é", "\t", "  ", "calc: 1/0 = 1\n", "part: \n", "\0")

    def damage(self, rnd, text):
        for _ in range(rnd.randint(1, 4)):
            a = rnd.randint(0, len(text))
            b = min(len(text), a + rnd.choice((0, 1, 5, 40)))
            text = text[:a] + rnd.choice(self.BITS) * rnd.randint(0, 2) + text[b:]
        return text

    def test_every_reader(self):
        rnd, path = random.Random(3), self.folder
        for source in texts(COURSES):
            read = next(r for name, r in READERS if name in source.as_posix())
            text = source.read_text("utf-8")[-6000:] if source.suffix == ".jsonl" else source.read_text("utf-8")
            target = path / source.name
            for _ in range(15):
                target.write_text(self.damage(rnd, text), "utf-8", newline="")
                problems = []
                read(target, problems)
                self.assertTrue(all(isinstance(p.line, int) and p.text for p in problems))


class AnyCourse(Anything):
    test_every_reader = None

    def test_whole_courses(self):
        rnd = random.Random(4)
        for name in ("money-basics", "el-corazon", "independencia-do-brasil"):
            folder = self.copy(COURSES / name)
            good = {p: p.read_text("utf-8") for p in texts(folder)}
            changed = set()
            for _ in range(15):
                for path in sorted(changed):
                    path.write_text(good[path], "utf-8", newline="")
                changed = set(rnd.sample(sorted(good), len(good) // 3))
                for path in sorted(changed):
                    path.write_text(self.damage(rnd, good[path]), "utf-8", newline="")
                limits.of(files.Course(folder))
                status(folder)


if __name__ == "__main__":
    unittest.main()
