"""The numbers of the dashboard and of the chat are the numbers of the engine, and nothing is shown that is not known."""
import json
import re
import unittest

from study_help import WithCourse

from parts import show
from parts.study import Study

GUIDE = """# Exam guide | S01-p1
questions: 20
minutes: 30
pass: 70%
50% | Interest | M01
30% | Loans | M02
20% | Saving | M03
"""


class Numbers(WithCourse):
    def test_equal_on_every_day(self):
        classes = [x["id"] for x in self.study.c.classes_in_order()]
        for n in range(7):
            self.day(n)
            self.read(classes[n])
            self.do_review(wrong=("simple-interest",) if n % 2 else ())
            d = self.study.state()
            m = json.loads(self.text("mastery.json"))
            with self.subTest(day=n):
                self.assertEqual([d["dash"][k] for k in ("mastered", "average")], [m[k] for k in ("mastered", "average")])
                self.assertEqual({k: v["status"] for k, v in d["kts"].items()}, {k: v["status"] for k, v in m["kts"].items()})
                text = "\n".join(show.progress(self.study, "en"))
                self.assertIn(f"**{m['mastered']}** of {m['of']} concepts", text)
                self.assertIn(f"{round(100 * m['average'])}%", text)
                self.assertIsNone(d["dash"]["ready"])                        # no exam guide: no number about the exam
                self.assertNotIn("Ready for the exam", text)

    def test_minutes_of_a_week(self):
        for n in range(9):
            self.day(n)
            self.study.page("M01-C01", 1, 60)
        self.assertEqual([w["minutes"] for w in self.study.state()["dash"]["weeks"]][:2], [7, 2])


class Ready(WithCourse):
    def test_weights_of_the_guide(self):
        (self.folder / "5-questions/guide.txt").write_text(GUIDE, "utf-8", newline="\n")
        self.study = Study(self.folder, self.clock)
        self.day(0)
        self.read("M01-C01")
        self.do_review()
        d = self.study.state()
        mean = lambda m: (lambda some: sum(some) / len(some))([v["recall"] for k, v in d["kts"].items() if self.study.kts[k]["home"].startswith(m)])
        r = d["dash"]["ready"]
        self.assertAlmostEqual(r["now"], .5 * mean("M01"), 1)
        self.assertEqual((r["pass"], [x["share"] for x in r["rows"]], r["rows"][1]["recall"]), (.7, [.5, .3, .2], 0))
        self.assertIn("(an estimate)", "\n".join(show.progress(self.study, "en")))


class Chat(WithCourse):
    def test_first_day(self):
        self.assertEqual(len(show.progress(self.study, "es")), 3)


class ChatAfterWeeks(WithCourse):
    PROGRESS = True

    def test_every_language(self):
        for lang in ("en", "es", "pt-BR"):
            lines = show.progress(self.study, lang)
            text = "\n".join(lines)
            with self.subTest(lang=lang):
                self.assertNotRegex(text, r"\bM\d\d\b|\bS\d\d-|\{|None|undefined")
                d = self.study.state()
                for k, x in d["kts"].items():                               # every idea stands there once in its module
                    self.assertEqual(sum(bool(re.search(rf"(: |, ){re.escape(self.study.kts[k]['name'])}(,|$)", y)) for y in lines if y.startswith("- ") and "·" not in y), 1, k)


class ChatPortuguese(ChatAfterWeeks):
    NAME = "independencia-do-brasil"


if __name__ == "__main__":
    unittest.main()
