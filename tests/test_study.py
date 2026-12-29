"""One student and the course: what is asked, what counts, and what is saved."""
import json
import unittest
from datetime import date, timedelta
from pathlib import Path

from study_help import FIRST, WithCourse, given
from parts import engine                                                    # noqa: E402
from parts.files import Course, read_history                                # noqa: E402
from parts.study import KEEP, Study, Wrong, judge, public, solution, streak  # noqa: E402


class Judge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = {}
        for name in ("money-basics", "el-corazon", "independencia-do-brasil"):
            cls.questions |= Course(Path(__file__).parent / "courses" / name).questions

    def test_every_question(self):
        kinds = set()
        for q in self.questions.values():
            kinds.add(q["type"])
            self.assertEqual(judge(q, given(q))[0], True, q["id"])
            self.assertEqual(judge(q, given(q, False))[0], False, q["id"])
            for odd in (None, [], "", {}, 7, [None], [["a"]], [[1, 2]], [{}]):
                self.assertFalse(judge(q, odd)[0], f"{q['id']} {odd}")
        self.assertGreaterEqual(len(kinds), 5)

    def test_the_kt_behind_the_error(self):
        q = next(q for q in self.questions.values() if q["type"] == "one" and any(w["kt"] != "self" for w in q["wrong"]))
        w = next(w for w in q["wrong"] if w["kt"] != "self")
        self.assertEqual(judge(q, [w["text"]]), (False, w["kt"]))

    def test_no_solution_goes_to_the_page(self):
        for q in self.questions.values():
            page = public(q)
            self.assertLessEqual(set(page), {"id", "type", "q", "options", "left", "image", "level"})
            if q["type"] == "order":
                self.assertNotEqual(page["options"], q["order"], q["id"])
            if q["type"] in ("word", "number"):
                self.assertNotIn("options", page)
            self.assertTrue(solution(q))


class Streak(unittest.TestCase):
    def test_days_in_a_row(self):
        for days, today, want in (({10}, 10, 1), (set(), 10, 0), ({7, 8, 9}, 10, 3), ({5, 6, 8, 9, 10}, 10, 5), ({5, 6, 9, 10}, 10, 2), ({1, 3, 4, 5, 6, 8, 9}, 9, 6)):
            self.assertEqual(streak(days, today), want, (days, today))


class Days(WithCourse):
    def test_the_first_day(self):
        s = self.study.state()
        self.assertEqual((s["first"], s["now"], s["nowReady"], s["done"], s["dash"]["mastered"], s["dash"]["streak"]), (True, "M01-C01", True, [], 0, 0))
        self.assertEqual(self.study.round(), {"questions": [], "left": 0})
        self.read("M01-C01")
        s = self.study.state()
        self.assertEqual((s["first"], s["now"], s["done"], s["dash"]["review"]["questions"], s["dash"]["streak"]), (False, "M01-C02", ["M01-C01"], 0, 1))

    def test_mastered_after_three_days(self):
        """The whole promise: 3 different days, and a last check with 3 questions."""
        self.read("M01-C01")
        kts, won, checks = set(self.study.read_kts()), set(), 0
        for n in range(1, 40):
            self.day(n)
            some = self.study.review()
            count = {k: sum(q["kts"][0] == k for q in some) for k in kts}
            before = self.study.replay()
            for k in kts:
                if count[k] and before[k].right_days == 2 and not before[k].mastered:
                    self.assertEqual(count[k], 3, k)
                    self.assertTrue(any(q["scene"] == "neutral" for q in some if q["kts"][0] == k) or not
                                    any(q["scene"] == "neutral" and not q["exam"] and q["kts"] == [k] for q in self.study.c.questions.values()), k)
                    checks += 1
            for q in some:
                won |= set(self.answer(q["id"])["mastered"])
        self.assertEqual(won, kts)
        self.assertEqual(checks, len(kts))
        self.assertEqual(self.study.state()["dash"]["mastered"], len(kts))

    def test_the_review_goes_on(self):
        """Closed in the middle: the rest is the same, and nothing is asked twice."""
        self.read("M01-C01")
        self.read("M01-C02")
        self.day(1)
        self.assertEqual(self.study.round()["left"], len(self.study.review()) - 15)
        first = [q["id"] for q in self.study.review()]
        self.answer(first[0])
        self.answer(first[1], False)
        again = Study(self.folder, self.clock)
        gone = first[1].rsplit("-", 1)[0]                                    # a wrong answer: this idea comes back another day
        self.assertEqual([q["id"] for q in again.review()], [q for q in first[2:] if q.rsplit("-", 1)[0] != gone])
        self.do_review()
        self.assertEqual(self.study.round(), {"questions": [], "left": 0})
        self.assertEqual(self.study.state()["dash"]["review"]["asked"], len(first) - sum(q.rsplit("-", 1)[0] == gone for q in first[2:]))

    def test_only_what_was_read(self):
        self.read("M01-C01")
        for n in range(1, 25):
            self.day(n)
            for q in self.study.review():
                self.assertFalse(q["exam"], "questions of the exam are never in a review")
                self.assertLessEqual(set(q["kts"]), self.study.read_kts(), "nothing that was not explained yet")
                self.answer(q["id"])

    def test_an_answer_counts_once(self):
        self.read("M01-C01")
        self.day(1)
        q = self.study.round()["questions"][0]["id"]
        k = q.rsplit("-", 1)[0]
        self.assertEqual(self.answer(q, False)["place"], "review")
        score = self.study.replay()[k].score
        self.assertEqual(self.answer(q)["place"], "again")
        self.assertEqual(self.study.replay()[k].score, score)
        other = next(x for x in self.study.c.questions if x not in {y["id"] for y in self.study.review()})
        self.assertEqual(self.answer(other)["place"], "again", "a question that nobody asked does not count")

    def test_error_of_another_kt(self):
        """In a question that mixes ideas, the idea behind the option gets the error, and the first one gets one more question."""
        c = self.study.c
        for x in c.classes_in_order():
            self.read(x["id"])
        q, w = next((q, w) for q in c.questions.values() if len(q["kts"]) > 1 and not q["exam"] and q["type"] == "one" for w in q["wrong"] if w["kt"] in q["kts"][1:])
        k = q["kts"][0]
        self.day(1)
        self.study.pick = lambda kt, level, read, used=(), **more: q if kt == k and q["id"] not in used else Study.pick(self.study, kt, level, read, used, **more)
        before = sum(x["kts"][0] == k for x in self.study.review())
        self.assertIn(q["id"], [x["id"] for x in self.study.review()])
        self.answer(q["id"], False, wrong=w["text"])
        self.assertEqual(sum(x["kts"][0] == k for x in self.study.review()), before)
        self.assertEqual(self.study.replay()[k].wrong_days, 0)
        self.assertEqual(self.study.replay()[w["kt"]].wrong_days, 1)

    def test_same_as_the_engine(self):
        self.read("M01-C01")
        for n in range(1, 6):
            self.day(n)
            self.do_review(wrong={"interest"} if n == 2 else ())
        s, saved = self.study.state(), json.loads(self.text("mastery.json"))
        kts = engine.replay(read_history(self.folder / "progress/history.jsonl", []))
        self.assertEqual(saved, engine.mastery(kts, list(self.study.kts), self.study.today))
        self.assertEqual({k: x["recall"] for k, x in s["kts"].items()}, {k: x["recall"] for k, x in saved["kts"].items()})
        self.assertEqual(s["dash"]["growth"][-1]["n"], saved["mastered"])

    def test_away(self):
        self.read("M01-C01")
        self.day(12)
        s = self.study.state()
        self.assertEqual((s["away"], s["dash"]["streak"]), (12, 0))
        self.do_review()
        self.assertEqual(self.study.state()["away"], 0)


class Pages(WithCourse):
    def test_only_real_pages(self):
        for bad in (("M01-C01", 0), ("M01-C01", 99), ("M09-C01", 1), (None, 1), ("M01-C01", "1"), ("M01-C01", True), ("M01-C01", None)):
            with self.assertRaises(Wrong):
                self.study.page(*bad, 10)
        for bad in ("nothing-e1", None, 3):
            with self.assertRaises(Wrong):
                self.study.answer(bad, [], 3, "review")
        with self.assertRaises(Wrong):
            self.study.answer("interest-e1", [], 3, "exam")
        self.assertEqual(self.text("history.jsonl"), "")

    def test_strange_seconds(self):
        for s, want in ((None, 0), (-5, 0), (float("nan"), 0), (1e9, 3600), ("9", 0), (True, 0), (12.6, 13)):
            self.study.page("M01-C01", 1, s)
            self.assertEqual(json.loads(self.text("history.jsonl").splitlines()[-1])["seconds"], want)

    def test_slow_page(self):
        self.study.page("M01-C01", 1, 900)
        self.study.page("M01-C01", 1, 900)
        self.assertEqual([m["why"] for m in self.study.c.marks], ["slow page"])

    def test_marks(self):
        q = "interest-m1"
        self.study.mark(q, "  I do not get it  ", "M01-C01-p2")
        self.study.mark("interest", "x" * 900, "../../x")
        a, b = self.study.c.marks
        self.assertEqual((a["note"], a["page"]), ("I do not get it", "M01-C01-p2"))
        self.assertEqual((len(b["note"]), "page" in b), (500, False))
        with self.assertRaises(Wrong):
            self.study.mark("nothing")
        self.assertEqual(Course(self.folder).problems, [])

    def test_a_doubtful_question(self):
        """The student knows the idea, but this question is wrong again and again: Claude looks at it."""
        self.read("M01-C01")
        self.day(1)
        q = next(x["id"] for x in self.study.round()["questions"] if "-m" in x["id"])
        self.answer(q, False)
        for n in range(2, 300):
            self.day(n)
            some = [x["id"] for x in self.study.round()["questions"]]
            for x in some:
                self.answer(x, x != q)
            if q in some:
                break
        self.assertIn((q, "check"), [(m["id"], m["why"]) for m in self.study.c.marks])

    def test_void(self):
        self.read("M01-C01")
        self.day(1)
        q = self.study.round()["questions"][0]["id"]
        k = q.rsplit("-", 1)[0]
        clean = self.study.replay()[k].score
        self.answer(q, False)
        path = self.folder / "progress/marks.jsonl"
        path.write_text(json.dumps({"at": self.clock().isoformat(timespec="seconds"), "id": q, "solved": "wrong solution", "void": True}) + "\n", "utf-8")
        self.study.load()
        self.assertEqual(self.study.replay()[k].score, clean)

    def test_settings(self):
        self.study.change(celebrate=False, goal=15, theme="dark", feeling=["M01-C01", "hard"])
        self.study.change(celebrate="no", goal=99, theme=["light"], feeling=["M09-C01", "hard"])
        self.study.change(feeling=["M01-C02", "terrible"])
        self.assertEqual(Study(self.folder, self.clock).settings, {"celebrate": False, "goal": 15, "theme": "dark", "feeling": {"M01-C01": "hard"}})
        (self.folder / "progress/settings.json").write_text("[broken", "utf-8")
        self.assertEqual(Study(self.folder, self.clock).settings, {"celebrate": True, "goal": 30, "theme": "light", "feeling": {}})


class Saved(WithCourse):
    def test_half_a_line(self):
        """The computer went off while it was writing: only this line is lost."""
        self.study.page("M01-C01", 1, 20)
        path = self.folder / "progress/history.jsonl"
        with open(path, "ab") as f:
            f.write(b'{"at":"2027-01-04T19')
        study = Study(self.folder, self.clock)
        study.page("M01-C01", 2, 20)
        self.assertEqual(len(read_history(path, [])), 2)
        self.assertEqual(len(Study(self.folder, self.clock).c.history), 2)

    def test_the_clock_goes_back(self):
        self.study.page("M01-C01", 1, 20)
        self.clock.at -= timedelta(hours=2)
        self.study.page("M01-C01", 2, 20)
        at = [e["at"] for e in self.study.c.history]
        self.assertEqual(at, sorted(at))

    def test_night(self):
        """At 1 a.m. it is still the evening before."""
        self.study.page("M01-C01", 1, 20)
        self.day(1, hour=1)
        self.study.page("M01-C01", 2, 20)
        self.assertEqual(len({engine.study_day(e["at"]) for e in self.study.c.history}), 1)

    def test_backup(self):
        for n in range(12):
            self.day(n)
            self.study.page("M01-C01", 1, 20)
            self.study.page("M01-C01", 2, 20)
        kept = sorted(p.name for p in (self.folder / "progress/backup").iterdir())
        self.assertEqual(kept, [(date(2027, 1, 4) + timedelta(days=n)).isoformat() for n in range(12 - KEEP, 12)])
        last = (self.folder / "progress/backup" / kept[-1] / "history.jsonl").read_text("utf-8")
        self.assertEqual(last.count("\n"), 22, "a copy of the evening before")

    def test_a_change_from_outside(self):
        """Claude corrects a question while the student has the page open."""
        self.study.state()
        path = self.folder / "5-questions/M01.txt"
        path.write_text(path.read_text("utf-8").replace(self.study.c.questions["interest-e1"]["q"], "A better text?", 1), "utf-8")
        self.study.load()
        self.assertEqual(self.study.c.questions["interest-e1"]["q"], "A better text?")

    def test_reading_writes_no_answer(self):
        self.read("M01-C01")
        before = self.text("history.jsonl")
        self.study.state(), self.study.round(), self.study.state()
        self.assertEqual(self.text("history.jsonl"), before)


class Story(WithCourse):
    PROGRESS = True

    def test_three_weeks(self):
        self.clock.at = FIRST.replace(year=2026, month=12, day=28)
        s = self.study.state()
        self.assertEqual(s["dash"]["mastered"], 11)
        self.assertTrue(s["dash"]["weak"])
        self.assertTrue(all(w["kt"] in s["kts"] for w in s["dash"]["weak"]))
        self.assertGreaterEqual(len(s["dash"]["weeks"]), 3)
        self.assertLessEqual(len(self.study.round()["questions"]), 15)

    def test_wrong_pair(self):
        """The student took one idea for another two times: the page offers to compare both."""
        self.read("M01-C01"), self.read("M01-C02"), self.read("M01-C03")
        c = self.study.c
        pairs = [set(x["kts"]) for x in c.compare]
        found = [(q, w) for q in c.questions.values() if len(q["kts"]) == 1 and q["type"] == "one" and not q["exam"] for w in q["wrong"] if {q["kts"][0], w["kt"]} in pairs]
        self.assertTrue(found)
        k = found[0][0]["kts"][0]
        out = [self.answer(q["id"], False, "class", wrong=w["text"]) for q, w in found if q["kts"][0] == k and w["kt"] == found[0][1]["kt"]]
        self.assertGreaterEqual(len(out), 2)
        self.assertEqual(out[-1].get("compare"), [k, found[0][1]["kt"]])


if __name__ == "__main__":
    unittest.main()
