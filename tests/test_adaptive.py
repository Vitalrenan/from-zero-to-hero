"""Adaptive practice, independent of the memory score and fixed exam ordering."""
import unittest

from study_help import WithCourse, given
from parts import engine, exam, study
from parts.files import Course


class Adaptive(WithCourse):
    def setUp(self):
        super().setUp()
        for x in self.study.c.classes_in_order():
            self.read(x["id"])

    def attempt(self, qid, right=True, wrong=None, assisted=False):
        q = self.study.c.questions[qid]
        return self.study.answer(qid, given(q, right, wrong), 30, "class", assisted)["practice"]

    def test_progression_and_resume(self):
        plan = self.attempt("percentage-e1")
        self.assertEqual(plan["target"], "medium")
        q1 = plan["question"]
        self.assertEqual(q1["level"], "medium")
        q2 = self.attempt(q1["id"])["question"]
        self.assertNotEqual(q2["id"], q1["id"])
        self.assertEqual(q2["level"], "medium")
        self.study = study.Study(self.folder, self.clock)
        hard = self.attempt(q2["id"])["question"]
        self.assertEqual(hard["level"], "hard")
        self.assertFalse(self.study.c.questions[hard["id"]]["exam"])
        self.assertGreater(len(self.study.c.questions[hard["id"]]["kts"]), 1)
        self.assertEqual(self.attempt("percentage-h1", False)["question"]["level"], "medium")
        self.assertEqual([e["level"] for e in Course(self.folder).history if e["type"] == "answer"],
                         ["easy", "medium", "medium", "hard"])

    def test_repeat_and_assistance(self):
        before = self.study.replay()["percentage"].score
        plan = self.attempt("percentage-e1", assisted=True)
        self.assertEqual(plan["reason"], "solo")
        self.assertNotEqual(plan["question"]["id"], "percentage-e1")
        self.assertEqual(self.study.replay()["percentage"].score, before)
        self.assertNotIn("percentage", engine.difficulty(self.study.c.history, {}))
        self.attempt("percentage-m1")
        self.day(1)
        self.assertEqual(self.attempt("percentage-m1")["target"], "medium")
        self.assertEqual(self.attempt("percentage-m2")["target"], "hard")
        old = [{k: v for k, v in e.items() if k != "level"} for e in self.study.c.history]
        self.assertEqual(engine.difficulty(old, {})["percentage"].level, "hard")
        self.assertEqual(engine.difficulty(old, {"percentage-m2": old[-1]["at"]})["percentage"].level, "medium")

    def test_only_the_concept_at_fault(self):
        self.attempt("percentage-m1")
        self.attempt("percentage-m2")
        q = self.study.c.questions["percentage-h1"]
        wrong = next(w["text"] for w in q["wrong"] if w["kt"] == "interest")
        plan = self.attempt(q["id"], False, wrong)
        self.assertEqual(plan["kt"], "interest")
        self.assertEqual(plan["target"], "medium")
        self.assertEqual(engine.difficulty(self.study.c.history, {})["percentage"].level, "hard")
        self.assertEqual(self.attempt(plan["question"]["id"], False)["target"], "easy")

    def test_the_second_try_was_no_help(self):
        """Wrong, then right, and no page was open: nobody says that this student had help."""
        q = self.study.c.questions["percentage-e1"]
        self.attempt(q["id"], False)
        again = lambda right: self.study.answer(q["id"], given(q, right), 9, "again")["practice"]["reason"]
        self.assertEqual((again(False), again(True)), ("revisit", "confirm"))

    def test_an_easy_question_is_never_alone(self):
        """After an error the review starts gently. Only an easy question would never fill the circle, so a medium one follows."""
        x = engine.KT()
        x.score, x.last_day, x.answered = .70, 10, True
        self.assertEqual(len(engine.review({"a": x}, 11, 15)[0][1]), 1)
        self.assertEqual(engine.review({"a": x}, 11, 15, None, {"a"}), [("a", ["easy", "medium"])])
        self.assertEqual(engine.review({"a": x}, 11, 1, None, {"a"}), [], "and both of them belong to the goal of the day")
        x.mastered = 5
        self.assertEqual(len(engine.review({"a": x}, 11, 15, None, {"a"})[0][1]), 1)
        self.day(1)
        for k in ("interest", "percentage"):
            self.answer(f"{k}-e1", k != "percentage")
        self.day(2)
        self.assertEqual(self.study.yesterday()[1] & {"interest", "percentage"}, {"percentage"})
        before, mine = self.study.replay()["percentage"].right_days, [q for q in self.study.review() if q["id"].startswith("percentage-")]
        self.assertEqual([q["level"] for q in mine], ["easy", "medium"])
        self.do_review()
        self.assertEqual(self.study.replay()["percentage"].right_days, before + 1)

    def test_easy_error_and_hard_success(self):
        self.assertEqual(self.attempt("percentage-e1", False)["reason"], "revisit")
        self.assertEqual(self.attempt("percentage-h1")["question"]["id"], "percentage-h2")

    def test_fallback_uses_real_level_and_no_exam_items(self):
        chosen = self.study.pick("percentage", "hard", {"percentage"})
        self.assertEqual(chosen["level"], "medium")
        all_ids = {q["id"] for q in self.study.c.questions.values() if not q["exam"]}
        self.assertIsNone(self.study.pick("percentage", "easy", self.study.read_kts(), all_ids))
        with self.assertRaises(study.Wrong):
            self.attempt("percentage-m4")

    def test_ambiguous_error_checks_one_idea(self):
        self.attempt("percentage-m1")
        self.attempt("percentage-m2")
        result = self.study.answer("percentage-h1", [], 21, "class")
        plan = result["practice"]
        self.assertEqual((plan["reason"], plan["target"]), ("verify", "easy"))
        self.assertEqual(plan["question"]["level"], "easy")
        self.assertEqual(engine.difficulty(self.study.c.history, {})["percentage"].level, "hard")

    def test_repeated_errors(self):
        self.assertEqual(self.attempt("percentage-m1", False)["target"], "easy")
        plan = self.attempt("percentage-m2", False)
        self.assertEqual(plan["reason"], "revisit")
        self.assertEqual(plan["question"]["level"], "easy")

    def test_exam_does_not_change(self):
        part = exam.start(self.study, "M01")
        self.assertTrue(all(q["level"] in engine.LEVEL.values() for q in part["questions"]))
        self.attempt("percentage-e1")
        self.assertEqual(exam.start(self.study, "M01")["questions"], part["questions"])
        answers = {q["id"]: {"given": given(self.study.c.questions[q["id"]]), "seconds": 22} for q in part["questions"]}
        done = exam.send(self.study, dict(exam=part["exam"], part=part["part"], answers=answers, later=[], on=0))
        result = exam.result(self.study, done["exam"], done["part"])
        self.assertTrue(all(a["level"] == self.study.c.questions[a["id"]]["level"] for a in result["answers"]))
        targets = engine.difficulty(self.study.c.history, {})
        for q in part["questions"]:
            self.assertIn(q["id"].rsplit("-", 1)[0], targets)


if __name__ == "__main__":
    unittest.main()
