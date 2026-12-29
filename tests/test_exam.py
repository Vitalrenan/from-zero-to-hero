"""The exams: which questions, parts, a break in the middle, the result, and the retake."""
import json
import os
import subprocess
import sys
import unittest

from study_help import HERE, WithCourse, given
from parts import engine, exam                                              # noqa: E402
from parts.files import Course, read_guide                                  # noqa: E402
from parts.study import Study, Wrong                                        # noqa: E402

GUIDE = "# Exam guide | S01-p1\nquestions: 65\nminutes: 130\npass: 70%\n50% | Interest | M01\n30% | Loans | M02, inflation\n20% | Saving | M03-C01, real-gain\n"


class Sizes(unittest.TestCase):
    def test_parts(self):
        for n, want in ((0, []), (1, [1]), (15, [15]), (16, [8, 8]), (17, [9, 8]), (40, [14, 13, 13]), (60, [15] * 4), (65, [13] * 5)):
            self.assertEqual(exam.sizes(n), want)


class Exam(WithCourse):
    def read_all(self, *modules):
        for x in self.study.c.classes_in_order():
            if not modules or x["id"][:3] in modules:
                self.read(x["id"])

    def take(self, k, wrong=(), empty=()):
        """One part. `wrong` = KTs of the questions that go wrong."""
        p = exam.start(self.study, k)
        answers = {q["id"]: {"given": given(self.study.c.questions[q["id"]], q["id"].rsplit("-", 1)[0] not in wrong), "seconds": 20} for q in p["questions"] if q["id"] not in empty}
        done = exam.send(self.study, {"exam": p["exam"], "part": p["part"], "answers": answers, "later": [], "on": 0})
        return p, exam.result(self.study, done["exam"], done["part"])

    def all_parts(self, k, wrong=()):
        out = [self.take(k, wrong)]
        while exam.about(self.study, k, self.study.done()).get("next"):
            out.append(self.take(k, wrong))
        return out

    def test_module_exam(self):
        self.read_all("M01")
        view = self.study.state()["exams"]
        self.assertEqual((view["modules"]["M01"]["ready"], view["modules"]["M02"]["ready"], view["final"]["ready"], view["mock"]), (True, False, False, None))
        self.assertEqual(view["modules"]["M01"]["parts"], [9, 8])
        asked = [q["id"] for p, _ in self.all_parts("M01") for q in p["questions"]]
        q = self.study.c.questions
        self.assertEqual(len(asked), len(set(asked)))
        self.assertEqual({q[x]["kts"][0] for x in asked}, set(exam.homes(self.study, "M01")), "every KT is asked")
        self.assertEqual(sum(len(q[x]["kts"]) > 1 for x in asked), 3, "one mixed question for 4 KTs")
        self.assertTrue(all(q[x]["exam"] for x in asked if len(q[x]["kts"]) == 1))
        self.assertLessEqual(sum(q[x]["scene"] != "neutral" for x in asked), .5 * len(asked))
        self.assertFalse(exam.about(self.study, "M01", self.study.done()).get("retake"))
        self.assertEqual(Course(self.folder).problems, [])

    def test_second_module(self):
        self.read_all("M01", "M02")
        p = exam.start(self.study, "M02")
        first = [self.study.c.questions[q["id"]] for q in p["questions"][:2]]
        self.assertEqual([(q["level"], q["kts"][0] in exam.homes(self.study, "M01")) for q in first], [("easy", True)] * 2, "2 easy ones of an older module to start")
        self.assertEqual(p["seen"], 0)

    def test_final(self):
        self.read_all()
        self.all_parts("M01")
        parts = self.all_parts("final")
        asked = [self.study.c.questions[q["id"]] for p, _ in parts for q in p["questions"]]
        self.assertTrue(all(len(p["questions"]) <= 15 for p, _ in parts))
        self.assertEqual({q["kts"][0] for q in asked}, set(self.study.kts))
        self.assertLessEqual(len(asked), exam.FINAL)
        self.assertTrue(all(q["scene"] == "neutral" for q in asked))
        first = {e["question"] for e in self.study.c.history if e["type"] == "answer" and e["exam"].startswith("M01")}
        self.assertFalse(first & {q["id"] for q in asked}, "always new questions")

    def test_final_of_a_large_course(self):
        """More KTs than questions: what is not mastered comes first."""
        self.read_all()
        self.addCleanup(setattr, exam, "FINAL", exam.FINAL)
        exam.FINAL = 10
        for n in range(1, 25):
            self.day(n)
            self.do_review(wrong={"loan", "inflation", "period"})
        some, _ = exam.gather(self.study, "final", "final")
        self.assertEqual(len(some), 10)
        self.assertLessEqual({"loan", "inflation", "period"}, {q["kts"][0] for q in some})

    def test_mock(self):
        (self.folder / "5-questions/guide.txt").write_text(GUIDE, "utf-8")
        self.study.load()
        self.assertEqual(self.study.c.problems, [])
        self.read_all()
        self.assertEqual(self.study.state()["exams"]["mock"]["parts"], [13] * 5)
        some, _ = exam.gather(self.study, "mock", "mock")
        home = lambda q: next(p["name"] for p in self.study.c.guide["parts"] if q["kts"][0] in p["kts"])
        count = {p["name"]: sum(home(q) == p["name"] for q in some) for p in self.study.c.guide["parts"]}
        self.assertEqual((count["Interest"], len({q["id"] for q in some})), (33, len(some)))
        self.assertGreater(count["Loans"], count["Saving"])
        self.assertLessEqual(len(some), 65)
        parts = self.all_parts("mock")
        self.assertEqual(parts[-1][1]["pass"], .7)
        self.assertEqual(parts[-1][1]["total"]["of"], len(some))
        self.assertIsNone(parts[0][1]["total"])

    def test_retake(self):
        self.read_all("M01")
        first = self.all_parts("M01", wrong={"period", "same-unit"})
        about = exam.about(self.study, "M01", self.study.done())
        self.assertEqual(about["retake"], {"n": 2, "from": "2027-01-05", "open": False})
        with self.assertRaises(Wrong):
            exam.start(self.study, "M01")
        self.day(1)
        p, r = self.take("M01", wrong={"period"})
        self.assertEqual((p["exam"], p["kind"], {q["id"].rsplit("-", 1)[0] for q in p["questions"]}), ("M01-retake1", "retake", {"period", "same-unit"}))
        self.assertFalse({q["id"] for q in p["questions"]} & {q["id"] for x, _ in first for q in x["questions"]}, "new questions")
        bad = [x["kt"] for x in r["rows"] if not x["ok"]]                   # the question can mix ideas: then it is the one behind the option
        self.assertEqual(len(bad), 1)
        self.assertIn(bad[0], next(self.study.c.questions[q["id"]]["kts"] for q in p["questions"] if q["id"].startswith("period-")))
        self.day(2)
        self.assertEqual([q["id"].rsplit("-", 1)[0] for q in self.take("M01")[0]["questions"]], bad)
        self.assertNotIn("retake", exam.about(self.study, "M01", self.study.done()))

    def test_a_break(self):
        """The window was closed, the computer was off: everything is still there."""
        self.read_all("M01")
        p = exam.start(self.study, "M01")
        a, b, c = [q["id"] for q in p["questions"][:3]]
        q = self.study.c.questions
        exam.save(self.study, {"exam": p["exam"], "part": 1, "answers": {a: {"given": given(q[a]), "seconds": 12}, b: {"given": given(q[b], False), "seconds": 9}, "loan-e1": {"given": "x"}}, "later": [c, "loan-e1"], "on": 2})
        self.assertEqual(Course(self.folder).problems, [])
        self.assertNotIn('"answer"', self.text("history.jsonl"), "nothing counts before it is handed in")
        for days in (0, 3):
            self.day(days)
            other = Study(self.folder, self.clock)
            again = exam.start(other, "M01")
            self.assertEqual((again["exam"], again["part"], set(again["answers"]), again["later"], again["on"]), (p["exam"], 1, {a, b}, [c], 2))
            self.assertEqual([x["id"] for x in again["questions"]], [x["id"] for x in p["questions"]])
            self.assertNotIn(q[a]["why"], json.dumps(again, ensure_ascii=False), "no solution before the end")
        self.assertEqual(exam.start(self.study, "final"), {"busy": "M01"})

    def test_result(self):
        self.read_all("M01")
        for n in range(1, 4):
            self.day(n)
            self.do_review()
        self.day(4)
        before = self.study.replay()
        p = exam.start(self.study, "M01")
        ids = [q["id"] for q in p["questions"]]
        bad, empty = ids[0], ids[1]
        got = {i: {"given": given(self.study.c.questions[i], i != bad), "seconds": 25} for i in ids if i != empty}
        exam.send(self.study, {"exam": p["exam"], "part": 1, "answers": got, "later": []})
        r = exam.result(self.study, p["exam"], 1)
        self.assertEqual((r["right"], r["of"]), (len(ids) - 2, len(ids)))
        answers = {a["id"]: a for a in r["answers"]}
        self.assertEqual([a["id"] for a in r["answers"]], ids)
        self.assertEqual(answers[empty]["yours"], [])
        self.assertTrue(answers[bad]["yours"])
        self.assertTrue(all(a["right"] and a["why"] for a in r["answers"]), "feedback for every question")
        now = self.study.replay()
        for row in r["rows"]:
            self.assertAlmostEqual(row["before"], before[row["kt"]].proficiency(self.study.today), delta=.0051)
            self.assertAlmostEqual(row["after"], now[row["kt"]].proficiency(self.study.today), delta=.0051)
        self.assertTrue(r["read"]["pages"])
        saved = exam.result(self.study, p["exam"], 1)
        self.day(9)
        self.do_review()
        self.assertEqual(exam.result(self.study, p["exam"], 1), saved, "the result of that day never changes")

    def test_one_right_answer_is_not_the_final_check(self):
        self.read_all("M01")
        for n in range(1, 40):
            self.day(n)
            kts = self.study.replay()
            if all(x.right_days == 2 and not x.mastered for x in kts.values()):
                break
            for q in self.study.review():
                if kts[q["kts"][0]].right_days < 2:
                    self.answer(q["id"])
        some = [k for k, x in self.study.replay().items() if x.right_days == 2]
        self.assertGreater(len(some), 8)
        self.all_parts("M01")
        self.assertEqual([k for k in some if self.study.replay()[k].mastered], [])

    def test_handed_in_twice(self):
        self.read_all("M01")
        p = exam.start(self.study, "M01")
        d = {"exam": p["exam"], "part": 1, "answers": {}, "later": []}
        exam.send(self.study, d)
        lines = self.text("history.jsonl")
        for again in (d, {**d, "part": 2}, {}, {"exam": ["x"], "part": "1"}):
            with self.assertRaises(Wrong):
                exam.send(self.study, again)
        self.assertEqual(self.text("history.jsonl"), lines)
        with self.assertRaises(Wrong):
            exam.start(self.study, "M07")
        with self.assertRaises(Wrong):
            exam.start(self.study, None)
        with self.assertRaises(Wrong):
            exam.start(self.study, "M03")
        with self.assertRaises(Wrong):
            exam.result(self.study, p["exam"], 2)

    def test_switched_off_while_handing_in(self):
        """The answers are saved, but the open exam is still there: they do not count twice."""
        self.read_all("M01")
        p = exam.start(self.study, "M01")
        path = self.folder / "progress/open-exam.json"
        old = path.read_bytes()
        exam.send(self.study, {"exam": p["exam"], "part": 1, "answers": {}, "later": []})
        path.write_bytes(old)
        self.assertEqual(exam.start(Study(self.folder, self.clock), "M01")["part"], 2)

    def test_strange_answers(self):
        self.read_all("M01")
        p = exam.start(self.study, "M01")
        q = p["questions"][0]["id"]
        for odd in (7, None, {}, [], [[]], [["a", 1]], "x" * 1000, ["a"] * 50, [{"a": 1}]):
            exam.save(self.study, {"exam": p["exam"], "part": 1, "answers": {q: {"given": odd}}, "later": [q, 7, {}], "on": "x"})
            self.assertEqual(self.study.c.open_exam["answers"], {}, odd)
        exam.save(self.study, {"exam": p["exam"], "part": 1, "answers": [q], "later": q})

    def test_a_question_that_is_gone(self):
        """Claude deleted a question while the exam was open."""
        self.read_all("M01")
        p = exam.start(self.study, "M01")
        gone = p["questions"][0]["id"]
        path = self.folder / "5-questions/M01.txt"
        text = path.read_text("utf-8")
        a = text.index(f"id: {gone} ")
        path.write_text(text[:a] + text[text.index("\n\n", a) + 2:], "utf-8")
        again = exam.start(self.study, "M01")
        self.assertEqual(len(again["questions"]), len(p["questions"]) - 1)
        exam.send(self.study, {"exam": p["exam"], "part": 1, "answers": {}, "later": []})
        self.assertEqual(exam.result(self.study, p["exam"], 1)["of"], len(p["questions"]) - 1)


class Guide(WithCourse):
    def test_mistakes(self):
        path = self.folder / "5-questions/guide.txt"
        for old, new, text in (("# Exam guide", "# Guide", "looks like"), ("questions: 65", "", "how many questions"), ("50%", "40%", "90% together"), ("M02, inflation", "M02, inflatoin", "Did you mean `inflation`"),
                               ("M03-C01", "M03-C09", "not in the syllabus"), ("S01-p1", "S09-p1", "not in the raw content"), ("pass: 70%", "pass: good", "looks like")):
            path.write_text(GUIDE.replace(old, new, 1), "utf-8")
            found = [p.text for p in Course(self.folder).problems if p.file.endswith("guide.txt")]
            self.assertTrue(any(text in x for x in found), (new, found))
        path.write_text("", "utf-8")
        self.assertIsNone(read_guide(path, []))


class Command(WithCourse):
    PROGRESS = True

    def command(self, *args):
        done = subprocess.run([sys.executable, str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts/mastery.py"), "exam", *args], cwd=self.folder, capture_output=True, text=True, encoding="utf-8", timeout=60, env={**os.environ, "PYTHONUTF8": "0"})
        return done.returncode, done.stdout + done.stderr

    def test_the_way(self):
        self.assertIn("The student is at part 2 of 2: 8 questions", self.command("M01")[1])
        self.assertIn("references/exams.md", self.command("mock")[1])
        self.assertIn("Known: M01, M02, M03, final", self.command("M7")[1])
        code, text = self.command("M02")
        self.assertEqual(code, 1)
        self.assertIn("not read these classes: M02-C02", text)
        before = self.text("history.jsonl")
        code, text = self.command("M02", "--anyway")
        self.assertEqual(code, 0, text)
        self.assertRegex(text, r"Made: M02-exam1, 9 questions in 1 part \(9\)")
        self.assertEqual(self.text("history.jsonl"), before)

    def test_new_questions_are_needed(self):
        path = self.folder / "progress/history.jsonl"
        lines = [json.loads(x) for x in path.read_text("utf-8").splitlines()]
        at = lines[-1]["at"]
        for q in self.study.c.questions.values():                          # everything about `loan` was asked
            if q["kts"][0] == "loan":
                lines.append({"at": at, "type": "answer", "place": "review", "question": q["id"], "right": True, "seconds": 9, "expected": 9})
        lines += [{"at": at, "type": "page", "topic": k, "seconds": 20, "expected": 20} for k in self.study.kts]
        path.write_text("".join(json.dumps(x) + "\n" for x in lines), "utf-8")
        code, text = self.command("M02")
        self.assertEqual(code, 1, text)
        self.assertRegex(text, r"1 KTs have no new question")
        self.assertRegex(text, r"loan-m5 \| medium \| exam: yes   and delete loan-m\d \(asked \d times\)")


if __name__ == "__main__":
    unittest.main()
