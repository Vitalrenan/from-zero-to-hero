"""Syllabus and journey: limits, the time until the exam, and the texts for the student in 3 languages."""
import json
import random
import re
import shutil
import sys
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts")]
from parts import files, forecast, limits, show                             # noqa: E402
from parts.extract import language                                          # noqa: E402
import test_files                                                           # noqa: E402
from test_command import run                                                # noqa: E402
from test_files import CLASS, COURSES, MONEY, texts                         # noqa: E402

INDEX, JOURNEY = "3-course/index.md", "3-course/journey.md"
TODAY = date(2026, 12, 27)
NINE = "\n".join(f"- C{n:02} | Class number {n} | 10 min" for n in range(1, 10))
LONG = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twenty-one"

MISTAKES = [  # file, old text, new text, part of the message, where the problem is: lines after the start of the new text
    (INDEX, "- Choose the cheapest of three loans", "- Understand loans", "nobody can test `Understand`"),
    (INDEX, "- Choose the cheapest of three loans\n", "", "1 goal. Write 2 to 7"),
    (INDEX, "- Choose the cheapest of three loans", "- Choose " + "the cheapest loan of many " * 5, "120 is the limit"),
    (INDEX, "| What is interest? |", "| What is interest, and why does every person in the world have to know what it means? |", "60 is the limit"),
    (INDEX, "| Comparing loans | 14 min", "| Comparing loans | 25 min", "Make two classes: 20 is the limit"),
    (INDEX, "| Comparing loans | 14 min", "| Comparing loans | 3 min", "5 is the least"),
    (INDEX, "| Comparing loans |", "| What is interest? |", "M02-C02 has the same title as M01-C01"),
    (INDEX, "# M02 Loans | S01-p15 to S01-p17, S02-sheet-Loans, S03, S04\n- C01 | The cost of a loan | 12 min\n", "# M02 Loans | S01-p15 to S01-p17, S02-sheet-Loans, S03, S04\n", "M02 has only 1 class"),
    (INDEX, "- C01 | The cost of a loan | 12 min\n- C02 | Comparing loans | 14 min", NINE, "M02 has 9 classes. 7 is the limit", -1),
    (INDEX, "- C01 | The cost of a loan | 12 min\n- C02 | Comparing loans | 14 min", "## M02-A Two loans\n" + NINE, "the submodule M02-A has 9 classes", -1),
    (INDEX, "- C02 | Comparing loans | 14 min", "- C02 | Comparing loans | 14 min\n## M02-A Two loans\n- C03 | More loans | 10 min", "M02-C02 is in no submodule"),
    (INDEX, ", S02-sheet-Loans, S03, S04", ", S04", "S02-sheet-Loans, S03: in no module. Every page of the student needs a place", 0, "M01"),
    (INDEX, "- Taxes: not in your files", "- Taxes: not in your files | S01-p3", "S01-p3 is not included, but a module uses it, too"),
    (INDEX, "- Taxes: not in your files", "- Taxes: not in your files | S01-p99", "is not in the raw content"),
    (JOURNEY, "theme: Formula 1 |", "theme: Perfumes |", "the theme is `Perfumes`, but profile.json says `Formula 1`"),
    (JOURNEY, "| Grand Prix | Practice | Race", "| Race | Practice | Race", "three different names"),
    (JOURNEY, "| Grand Prix | Practice | Race", "| The largest Grand Prix of the year | Practice | Race", "24 is the limit"),
    (JOURNEY, "device-tv", "device-tv, book, school, music", "9 icons. 8 is the limit"),
    (JOURNEY, "M03-C01 | A little after every race\nM03-C02 | Prices race, too", "M03-C01 | A little after every race", "M03-C02: no line"),
    (JOURNEY, "M03-C02 | Prices race, too", "M03-C02 | Three banks on the grid, one winner", "M03-C02 has the same line as M02-C02"),
    (JOURNEY, "M02-C02 | Three banks on the grid, one winner", "M02-C02 | Comparing loans", "only the title again"),
    (JOURNEY, "M03-C02 | Prices race, too", "M03-C02 | " + "Prices race, too, and " * 5, "80 is the limit"),
    (CLASS, "class: Simple and compound interest", "class: Compound interest", "but the syllabus says `Simple and compound interest`", None),
    (CLASS, "minutes: 12", "minutes: 15", "it has 15 minutes, but the syllabus says 12", None),
    (CLASS, "idea: You also earn", f"idea: {LONG} {LONG} You also earn", "45 is the limit", None),
    (CLASS, "- Year 1:", "- One\n- Two\n- Three\n- Year 1:", "6 bullets. 5 is the limit", None),
    (CLASS, "diagram: bars", "more: bars", "has nothing to look at", None),
    (CLASS, "done:", "more:", "has no line `done:`", None),
    (CLASS, "overview: boxes", "done: boxes", "has no line `overview:`", None),
    (CLASS, "from: S01-p12,", "from: S01-p16,", "S01-p16 is not in M01 of the syllabus"),
    (CLASS, "world: Formula 1 | ", f"world: Formula 1 | {LONG} ", "20 is the limit"),
    (INDEX, "course: Money basics", "course: money Basics", "the course is `money Basics` here and `Money basics` in course.json", None),
    ("course.json", '"approved": "2026-12-06"', '"approved": null', "the student has not said yes to the syllabus", None)]


class Limits(test_files.Folder):
    def test_file_and_line(self):
        folder = self.copy()
        for name, old, new, message, *where in MISTAKES:
            with self.subTest(file=name, new=new[:60]):
                path = folder / name
                good = path.read_text("utf-8")
                self.assertGreaterEqual(good.count(old), 1, "the test is old: this text is not in the file")
                path.write_text(good.replace(old, new, 1), "utf-8", newline="")
                found = [p for p in limits.of(files.Course(folder)) if p.file == name and message in p.text]
                path.write_text(good, "utf-8", newline="")
                self.assertTrue(found, message)
                if where[:1] != [None]:
                    want = good[:good.index(where[1] if len(where) > 1 else old)].count("\n") + 1 + (where[0] if where else 0)
                    self.assertEqual(found[0].line, want, found[0].text)

    def test_language(self):
        folder = self.copy()
        path = folder / INDEX
        spanish = (COURSES / "el-corazon" / INDEX).read_text("utf-8").replace("language: es", "language: en").replace("S02", "S04").replace("S03-p1 to S03-p3", "S03")
        path.write_text(spanish, "utf-8")
        self.assertIn("is in Spanish, but the course is in English", " ".join(p.text for p in limits.of(files.Course(folder), "course")))

    def test_nothing_before_the_yes(self):
        folder = self.copy()
        (folder / INDEX).unlink()
        found = limits.of(files.Course(folder), "course")
        self.assertIn("is missing, but there is already: 3-course/journey.md, class files", " ".join(p.text for p in found if p.file == INDEX))

    def test_a_small_and_a_neutral_course(self):
        """One photo, one module, one class. And nobody has answered message 2."""
        folder = self.copy()
        self.back(folder)
        (folder / INDEX).write_text("---\ncourse: Money basics\nlanguage: en\nfor: Me\nbefore: Nothing\n---\n# Goals\n- Compare two loans\n- Calculate what a loan costs\n"
                                    "# M01 Two loans | S03\n- C01 | Two loans | 10 min\n# Not included\n- The other files: later | S01-p1 to S01-p19, S02-sheet-Savings, S02-sheet-Loans, S04\n", "utf-8")
        (folder / JOURNEY).write_text("theme: neutral\ngoal: Choose the cheaper of two loans\nM01 | Two offers on one whiteboard\nM01-C01 | The smaller payment is not the cheaper loan\n", "utf-8")
        (folder / "profile.json").write_text("{}", "utf-8")
        c = files.Course(folder)
        self.assertEqual(limits.of(c), [])
        said = "\n".join(show.journey(c))
        self.assertIn("**Module 1: Two loans**", said)
        self.assertIn("- Class 1: **Two loans**, 10 min. The smaller payment is not the cheaper loan", said)
        self.assertIn("- Exam: Module exam", said)
        self.assertIn("- The other files: later · *money-basics.pdf, savings.xlsx, words.txt*", show.syllabus(c, None, TODAY))
        path = folder / JOURNEY
        path.write_text(path.read_text("utf-8").replace("theme: neutral", "theme: Music | Album | Track | Concert"), "utf-8")
        self.assertIn("Without answers the theme is `neutral`", limits.of(files.Course(folder))[0].text)

    def test_a_course_can_be_too_large(self):
        folder = self.copy()
        path = folder / INDEX
        text = path.read_text("utf-8")
        more = "".join(f"# M{m:02} Module number {m} | S01-p1\n" + "".join(f"- C{k:02} | Class {k} of {m} | 10 min\n" for k in range(1, 8)) + "\n" for m in range(4, 13))
        path.write_text(text.replace("# Not included", more + "# Not included"), "utf-8")
        self.assertIn("70 classes. 60 is the limit", " ".join(p.text for p in limits.of(files.Course(folder), "course")))


class Forecast(unittest.TestCase):
    """Dates are only an estimate. But they must never contradict each other."""

    def course(self, classes, minutes=12):
        return forecast.stops([{"classes": [{"id": "", "minutes": minutes}] * min(5, classes - i)} for i in range(0, classes, 5)])

    def test_order(self):
        for classes in (3, 10, 25):
            before = None
            for minutes, goal in files.MINUTES.items():
                got = forecast.look(self.course(classes), minutes, goal)
                self.assertLessEqual(got["read"][0], got["read"][1], "a quick student is never later")
                self.assertLessEqual(got["mastered"][0], got["mastered"][1])
                self.assertTrue(all(r <= m for r, m in zip(got["read"], got["mastered"])), "first read, then mastered")
                self.assertTrue(before is None or got["read"][1] <= before, "more time a day, never later")
                before = got["read"][1]

    def test_more_time_a_day_is_never_worse(self):
        """Luck must not turn it around, also not in a small course."""
        for classes in (4, 7):
            for exam in (14, 20, 26, 33):
                a, b, c = (forecast.look(self.course(classes), m, g, exam)["share"][1] for m, g in files.MINUTES.items())
                self.assertTrue(a <= b + .03 and b <= c + .03, (classes, exam, a, b, c))

    def test_like_the_simulated_students(self):
        """tests/students.py: 60 KTs, 30 questions a day, 44 days. Here the time for reading counts, too."""
        stops = self.course(15, 13)
        self.assertEqual(sum(n for _, n in stops), 60)
        quick, typical = forecast.look(stops, 20, 30)["mastered"]
        self.assertTrue(35 <= quick <= 50 and 55 <= typical <= 75, (quick, typical))

    def test_the_exam(self):
        verdicts = [forecast.fits(self.course(7), 20, 30, day) for day in range(1, 50, 2)]
        self.assertEqual(verdicts, sorted(verdicts, key=("no", "tight", "yes").index), "more days never make it worse")
        self.assertEqual({verdicts[2], verdicts[-1]}, {"no", "yes"})
        self.assertIn("tight", verdicts)

    def test_room_and_fits_say_the_same(self):
        for days in (7, 21, 30, 45, 77):
            for minutes, goal in files.MINUTES.items():
                n = forecast.room(days, minutes, goal)
                verdict = forecast.fits(self.course(n), minutes, goal, days)
                self.assertIn(verdict, ("yes",) if days >= 30 else ("yes", "tight"), (days, minutes, n))
                self.assertNotEqual(forecast.fits(self.course(n + 3), minutes, goal, days), "yes", (days, minutes, n))

    def test_an_exam_in_many_years(self):
        """2072 instead of 2027: the answer comes at once, and one course has 60 classes at most."""
        start = time.time()
        self.assertEqual(forecast.room(16_500, 30, 45), limits.CLASSES)
        self.assertEqual(forecast.fits(self.course(7), 20, 30, 16_500), "yes")
        self.assertLess(time.time() - start, 10)

    def test_an_exam_very_soon(self):
        """Mastered = right on 3 different days, and a last check. In 10 days nobody gets there, also with 2 classes."""
        self.assertEqual(forecast.fits(self.course(2), 20, 30, 10), "tight")
        self.assertEqual(forecast.fits(self.course(2), 20, 30, 30), "yes")
        self.assertGreaterEqual(forecast.look(self.course(2), 20, 30, 30)["share"][1], forecast.ENOUGH)


class Show(test_files.Folder):
    def test_everything_is_there(self):
        for folder in sorted(COURSES.iterdir()):
            c = files.Course(folder)
            self.assertEqual(limits.of(c), [])
            for lang in files.LANGUAGES:
                with self.subTest(course=folder.name, lang=lang):
                    words, one, two = show.Words(lang), show.syllabus(c, lang, TODAY), show.journey(c, lang)
                    self.assertNotIn(words.all["approve"], one, "the student has said yes already")
                    c.course["approved"], day = None, c.course["approved"]
                    one, c.course["approved"] = show.syllabus(c, lang, TODAY), day
                    both = "\n".join(one + two)
                    self.assertNotRegex(both, r"\{\w+\}|None")
                    self.assertEqual(one[-1], words.all["approve"])
                    for lines, mark in ((one, r"\d\. (.+) · \d+ min"), (two, r"- .+: \*\*(.+)\*\*, \d+ min")):
                        found = [m[1] for line in lines if (m := re.match(mark, line))]
                        self.assertEqual(found, [x["title"] for x in c.classes_in_order()], "every class once, in the order of the syllabus")
                    for g in c.index["goals"]:
                        self.assertIn(f"- {g['text']}", one)
                    for line in c.journey["lines"].values():
                        self.assertIn(line, both)
                    self.assertIn(c.journey["goal"], both)
                    mine = [v for v in words.all.values() if isinstance(v, str) and v in both and len(v) > 14]
                    other = [v for x in files.LANGUAGES if x != lang for v in show.texts(x).values() if isinstance(v, str) and len(v) > 14 and v not in mine]
                    self.assertFalse([v for v in other if v in both], "no word of another language")

    def test_dates_and_times(self):
        self.assertEqual([show.Words(x).day(date(2027, 3, 14), TODAY) for x in files.LANGUAGES], ["14 March", "14 de marzo", "14 de março"])
        self.assertEqual([show.Words(x).day(date(2027, 3, 1), TODAY) for x in files.LANGUAGES], ["1 March", "1 de marzo", "1º de março"])
        self.assertEqual([show.Words(x).day(date(2028, 3, 14), TODAY) for x in files.LANGUAGES], ["14 March 2028", "14 de marzo de 2028", "14 de março de 2028"])
        self.assertEqual([show.Words("en").time(x) for x in (45, 60, 84, 120)], ["45 min", "1 h", "1 h 24 min", "2 h"])
        self.assertEqual([show.Words("pt-BR")("classes", x) for x in (1, 7)], ["1 aula", "7 aulas"])

    def test_pages(self):
        c = files.Course(MONEY)
        self.assertEqual(show.pages(c, ["S01-p1", "S01-p2", "S01-p5", "S02-sheet-Loans", "S03"]), "money-basics.pdf (1–2, 5), savings.xlsx (Loans), whiteboard.jpg")
        self.assertEqual(show.pages(c, [f"S01-p{n}" for n in range(1, 20)]), "money-basics.pdf", "all pages: only the name")
        self.assertEqual(show.pages(c, [f"S01-p{n}" for n in (1, 3, 5, 7, 9, 11, 13)]), "money-basics.pdf (1, 3, 5, 7, …, 13)")
        self.assertEqual(show.pages(files.Course(COURSES / "independencia-do-brasil"), ["S03-p2"]), "datas.docx", "a Word file has no page numbers that the student knows")

    def time(self, exam, minutes=20, index=None):
        folder = self.copy()
        d = json.loads((folder / "course.json").read_text("utf-8")) | {"exam_date": exam and (TODAY + timedelta(days=exam)).isoformat(), "minutes_a_day": minutes}
        (folder / "course.json").write_text(json.dumps(d), "utf-8")
        return "\n".join(show.time(files.Course(folder), show.Words("en"), TODAY))

    def test_the_exam(self):
        self.assertIn("there is enough time, also for the reviews", self.time(77))
        self.assertNotIn("%", self.time(77), "no promise when there is enough time")
        stops = forecast.stops(files.Course(MONEY).index["modules"], show.home(files.Course(MONEY)))
        tight = max(day for day in range(10, 40) if forecast.fits(stops, 20, 30, day) == "tight")
        self.assertRegex(self.time(20), r"^With 20 .+\nExam on 16 January: enough time for the classes, but little for the reviews\nOn that day you probably master \d+ to \d+% of it$", "no promise for an exam very soon")
        self.assertRegex(self.time(tight), r"enough time for the classes, but little for the reviews\nOn that day you probably master .+%.*\nWith 30 minutes a day it fits")
        self.assertRegex(self.time(28, 10), r"^Exam on 24 January: with 10 minutes a day there is not enough time for everything\nOn that day .+\n"
                                            r"With 10 minutes a day there is time for .+\nWith 30 minutes a day it fits$")
        self.assertRegex(self.time(10, 20), r"With 20 minutes a day there is time for .+\nWith 30 minutes a day there is time for .+$")
        self.assertRegex(self.time(5), r"^Exam on 1 January: .+\nUntil then there is no time to master it: .+\nWith 20 minutes a day there is time for about 3 classes$", "not `0%`, and no line that does not help")
        for over in (0, -5, None):
            self.assertRegex(self.time(over), r"^With 20 minutes a day, .+ around \d+ January\nYou master most of it between .+$")
        for minutes in files.MINUTES:                                       # first all classes, then most of it
            for folder in COURSES.iterdir():
                c = files.Course(folder)
                c.course |= {"exam_date": None, "minutes_a_day": minutes}
                read, mastered = show.time(c, show.Words("en"), TODAY)
                days = [date(2026 + (m[1] != "December"), show.Words("en").all["months"].index(m[1]) + 1, int(m[0])) for m in re.findall(r"(\d+) ([A-Z][a-z]+)", f"{read} {mastered}")]
                self.assertEqual(days, sorted(days), (folder.name, read, mastered))

    def test_a_large_course(self):
        """More than 15 classes: one line for a module, and submodules have a title in a smaller course."""
        folder = self.copy()
        path = folder / INDEX
        text = path.read_text("utf-8")
        more = "".join(f"# M{m:02} Module number {m} | S01-p1\n" + "".join(f"- C{k:02} | Class {k} of {m} | 10 min\n" for k in range(1, 7)) + "\n" for m in (4, 5))
        path.write_text(text.replace("# Not included", more + "# Not included"), "utf-8")
        said = show.syllabus(files.Course(folder), None, TODAY)
        self.assertLess(len(said), 45)
        self.assertIn("**Module 4: Module number 4** · 6 classes · 1 h  ", said)
        self.assertIn(" · ".join(f"Class {k} of 4" for k in range(1, 7)) + "  ", said)
        way = show.journey(files.Course(folder))
        self.assertIn("- 6 classes: " + " · ".join(f"Class {k} of 4" for k in range(1, 7)), way)
        self.assertIn("- Practice 3 (class 3): **Months and years**, 14 min. Never compare laps with minutes", way, "module 1 has every class")
        path.write_text(text.replace("- C01 | What", "## M01-A First steps\n- C01 | What").replace("- C03 | Months", "## M01-B Time\n- C03 | Months"), "utf-8")
        said = "\n".join(show.syllabus(files.Course(folder), None, TODAY))
        self.assertIn("\n*First steps*\n\n1. What is interest? · 10 min\n2. Simple and compound interest · 12 min\n\n*Time*\n\n3. Months and years", said)

    def test_ready_for_the_chat(self):
        folder = self.copy()
        code, text = run("show", "syllabus", "--language", "pt-BR", folder=folder)
        self.assertEqual(code, 0, text)
        self.assertTrue(text.startswith("**Ementa: Money basics**\n"), "only the message: Claude sends everything that stands here")
        self.assertEqual(run("show", "journey", folder=folder)[0], 0)
        path = folder / INDEX
        good = path.read_text("utf-8")
        path.write_text(good.replace("Comparing loans | 14 min", "Comparing loans | 40 min"), "utf-8")
        code, text = run("show", "syllabus", folder=folder)
        self.assertEqual(code, 1)
        self.assertRegex(text, r"^3-course/index.md:19  M02-C02 takes 40 minutes.+\nCorrect this first. Then show it to the student.\n$")
        path.write_text(good, "utf-8")
        course = folder / "course.json"
        course.write_text(course.read_text("utf-8").replace('"2026-12-06"', "null"), "utf-8")
        self.assertEqual(run("show", "syllabus", folder=folder)[0], 1, "class files are there, but nobody has said yes")
        self.assertIn("has not said yes to the syllabus", run("show", "journey", folder=folder)[1])
        self.back(folder, JOURNEY)
        code, text = run("show", "syllabus", folder=folder)
        self.assertEqual(code, 0, text)
        self.assertRegex(text, r"\nIs this the course you want\? .+\n$")

    def test_a_whole_file(self):
        """`S01` in the syllabus is every page of this file."""
        folder = self.copy()
        path = folder / INDEX
        path.write_text(path.read_text("utf-8").replace("S01-p15 to S01-p17, S02-sheet-Loans, S03, S04", "S01-p2, S01, S02, S03, S04"), "utf-8")
        c = files.Course(folder)
        self.assertEqual(limits.of(c, "course"), [])
        self.assertEqual((len(c.index["modules"][1]["from"]), c.index["modules"][1]["from"][:2]), (23, ["S01-p2", "S01-p1"]))
        self.assertEqual(show.pages(c, ["S01-p1", "S01-p2", "S01-p4"]), "money-basics.pdf (1–2, 4)")
        del c.raw["S01-p3"]
        self.assertEqual(show.pages(c, ["S01-p1", "S01-p2", "S01-p4"]), "money-basics.pdf (1–4)", "a page that was skipped makes no gap")
        path.write_text(path.read_text("utf-8").replace("S01-p2, S01, S02", "S01-p15 to S01-p20, S02"), "utf-8")
        c = files.Course(folder)
        self.assertEqual(limits.of(c, "course"), [], "page 20 is empty: the report says so, and a range can go over it")
        self.assertEqual(c.index["modules"][1]["from"][:6], ["S01-p15", "S01-p16", "S01-p17", "S01-p18", "S01-p19", "S02-sheet-Savings"])
        path.write_text(path.read_text("utf-8").replace("- Taxes: not in your files", "- Taxes: not in your files\n- Empty page: no content | S01-p20"), "utf-8")
        c = files.Course(folder)
        said = "\n".join(show.syllabus(c, None, TODAY))
        self.assertEqual(limits.of(c, "course"), [])
        self.assertTrue("- Taxes: not in your files" in said and "Empty page" not in said, "an empty page is no news for the student")
        path.write_text(path.read_text("utf-8").replace("S01-p15 to S01-p20, S02", "S01, S09"), "utf-8")
        self.assertIn("`S09` is not in the raw content", " ".join(p.text for p in limits.of(files.Course(folder), "course")))


class Outline(test_files.Folder):
    def test_every_page(self):
        for folder in sorted(COURSES.iterdir()):
            c = files.Course(folder)
            lines = show.outline(c)
            for where, x in c.raw.items():
                self.assertTrue(any(x["title"] in line and re.search(rf"^  {where.partition('-')[2] or 'text'} ", line) for line in lines), where)
        self.assertNotIn("chapters:", "\n".join(lines), "these chapters are only the titles of the pages")

    def test_a_long_file(self):
        folder = self.folder / "c"
        (folder / "2-raw-content").mkdir(parents=True)
        shutil.copy(MONEY / "course.json", folder)
        top = "---\nsource: S01\nfile: book.pdf\nlanguage: en\nfingerprint: x\n---\n\n"
        title = lambda n: "The same title" if n in (7, 8, 9) else f"A page with a long title, so that this file is too large for one look: {n}"
        (folder / "2-raw-content/S01-part-01.md").write_text(top + "\n".join(f"## S01-p{n} · {title(n)}\n- two words\n" for n in range(1, 901)), "utf-8")
        report = "\n".join(f"S01-p{n} | text ✔" + (" | picture: later" if n == 5 else "") for n in range(1, 901))
        (folder / "2-raw-content/report.md").write_text(f"S01 | book.pdf | 900 pages | en\n# S01 contents: p1 First part · p450 Second part\n{report}\n", "utf-8")
        c, seen, start = files.Course(folder), [], None
        for _ in range(9):
            lines = show.outline(c, start)
            self.assertLess(len("\n".join(lines)), 27_000)
            seen += [line for line in lines if re.match(r"  p\d", line)]
            more = re.search(r"--from (S01-p\d+)", lines[-1])
            if not more:
                break
            start = more[1]
        self.assertEqual(len(seen), 898)
        self.assertEqual(len(set(seen)), 898)
        self.assertIn("  p7 to p9 The same title (6)", seen)
        self.assertRegex(seen[4], r"^  p5 A page .+\* \(2\)$")
        self.assertIn("  chapters: p1 First part · p450 Second part", show.outline(c))

    def test_small_material_small_course(self):
        """There is time for 16 classes, but 19 slides are no material for 16 classes."""
        c = files.Course(self.copy())
        c.course["exam_date"] = "2027-03-14"
        self.assertRegex(show.room(c, TODAY), r"^Exam in 77 days, 20 minutes a day: there is time for about 16 classes .+ But the files have only about \d+ words: material for 10 classes at most\. ")
        c.course["exam_date"] = "2027-01-06"
        self.assertRegex(show.room(c, TODAY), r"^Exam in 10 days, 20 minutes a day: there is time for about 4 classes of 12 minutes, with the reviews\.$")
        c.course["exam_date"] = None
        self.assertIn("material for 10 classes at most", show.room(c, TODAY))
        c.raw = {"S03": c.raw["S03"]}
        self.assertIn("material for 1 class at most", show.room(c, TODAY))
        c.raw = {f"S01-p{n}": {"title": "x", "text": "word " * 300} for n in range(1, 40)}
        self.assertNotIn("material", show.room(c, TODAY), "a book has enough material")

    def test_the_command(self):
        code, text = run("outline", folder=MONEY)
        self.assertEqual(code, 0, text)
        self.assertRegex(text, r"\n(Exam in \d+ days?, 20 minutes a day: there is time for about \d+ class(es)? of 12 minutes, with the reviews|No exam date: .+)\..*\n$")
        self.assertIn("is not a page of the raw content", run("outline", "--from", "S01-p99", folder=MONEY)[1])


class References(test_files.Folder):
    """The examples in the rules for Claude must be right for the readers."""

    def example(self, name, start):
        text = (HERE.parent / "plugin/skills/from-zero-to-hero" / "references" / name).read_text("utf-8")
        found = [b for b in re.findall(r"```text\n(.+?)```", text, re.S) if b.startswith(start)]
        self.assertEqual(len(found), 1, name)
        return found[0]

    def test_examples(self):
        for name, start, read, path in (("syllabus.md", "---\ncourse:", files.read_index, "index.md"), ("your-world.md", "theme:", files.read_journey, "journey.md"),
                                        ("classes.md", "---\nclass:", files.read_class, "C02-simple-and-compound-interest.md")):
            problems, target = [], self.folder / path
            target.write_text(self.example(name, start), "utf-8")
            read(target, problems)
            self.assertEqual(problems, [], name)

    def test_the_syllabus_example_is_a_good_one(self):
        folder = self.copy()
        self.back(folder, JOURNEY)
        (folder / INDEX).write_text(self.example("syllabus.md", "---\ncourse:").replace("S01-p18 to S01-p19", "S01-p18 to S01-p19, S02-sheet-Savings"), "utf-8")
        self.assertEqual(limits.of(files.Course(folder)), [])

    def test_names_for_a_theme(self):
        rows = re.findall(r"^\| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", (HERE.parent / "plugin/skills/from-zero-to-hero" / "references/your-world.md").read_text("utf-8"), re.M)
        rows = [r for r in rows if r[0] not in ("Hobby", "---")]
        self.assertEqual(len(rows), 12, "the 11 hobbies of form 2, and a career")
        for what, *langs in rows:
            for names in langs:
                three = names.split(", ")
                self.assertEqual((len(three), len(set(three))), (3, 3), what)
                self.assertTrue(all(len(x) <= 24 for x in three), what)

    def test_icons(self):
        """The list in the rules is shorter than the file: only names, and without the signs of the pages."""
        text = (HERE.parent / "plugin/skills/from-zero-to-hero" / "references/your-world.md").read_text("utf-8")
        names = re.findall(r"`([a-z0-9-]+)`", text[text.index("**Icons:**"):text.index("## Rules for every scene")])
        self.assertEqual([x for x in names if x not in files.icons()], [])
        self.assertEqual(len(names), len(set(names)))
        left = "alert-triangle arrow-left arrow-right arrows-left-right check chevron-down chevron-right clipboard-check eye eye-off file-text flag-3 folder layout-dashboard list-check message-question minus moon player-pause player-play plus refresh repeat send settings sun table target-arrow x"
        self.assertEqual(set(files.icons()) - set(names), set(left.split()), "every other icon is in the list")

    def test_all_files_are_named(self):
        """SKILL.md names every reference, and nothing that does not exist."""
        skill = (HERE.parent / "plugin/skills/from-zero-to-hero" / "SKILL.md").read_text("utf-8")
        named = set(re.findall(r"references/([a-z-]+\.md)", skill))
        there = {p.name for p in (HERE.parent / "plugin/skills/from-zero-to-hero" / "references").glob("*.md")}
        self.assertEqual(there, named)


class Damage(test_files.Folder):
    """Random damage in the four files: a problem or a text, but never a crash."""

    def test_the_way_of_the_command(self):
        rnd, any_file, shown = random.Random(5), test_files.Anything(), 0
        for name in ("money-basics", "independencia-do-brasil"):
            folder = self.copy(COURSES / name)
            good = {p: p.read_text("utf-8") for p in texts(folder) if p.name in ("index.md", "journey.md", "course.json", "profile.json", "report.md")}
            for _ in range(60):
                path = rnd.choice(sorted(good))
                path.write_text(any_file.damage(rnd, good[path]), "utf-8", newline="")
                c = files.Course(folder)
                self.assertTrue(show.outline(c) and show.room(c, TODAY))
                if c.index and c.journey and not limits.of(c, "course"):
                    shown += 1
                    self.assertTrue(show.syllabus(c, None, TODAY) and show.journey(c))
                path.write_text(good[path], "utf-8", newline="")
        self.assertGreater(shown, 5)


if __name__ == "__main__":
    unittest.main()
