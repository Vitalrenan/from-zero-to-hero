"""Offline illustrations and feedback for a real course copied into a temporary directory."""
import unittest
from study_help import WithCourse, given
from parts import draw, exam, quality, site, study
from parts.files import Course


class Visuals(WithCourse):
    def change(self, extra):
        path = self.folder / "5-questions/M01.txt"
        text = path.read_text("utf8")
        path.write_text(text.replace('! "Percent"', extra + '\n! "Percent"', 1), encoding="utf8")
        return Course(self.folder)

    def test_frames(self):
        d = {"kind": "illustration", "parts": ["First :: berry Strawberry + cocoa Chocolate",
                                               "Same pair :: cocoa Chocolate + berry Strawberry"]}
        figure = site.figure({"diagram": d}, "en", {})
        self.assertEqual(figure.count('class="v-frame"'), 2)
        self.assertEqual(figure.count('<svg '), 4)
        self.assertIn("Same pair", figure)
        self.assertTrue(draw.broad(d))
        self.assertNotIn("cocoa", quality.diagram_text(d))
        self.assertIn("Strawberry", quality.diagram_text(d))
        for part in ["Missing label :: box", "Wrong :: unknown label", "A :: lemon " + "x" * 29, "No symbols"]:
            self.assertTrue(draw.problem({"kind": "illustration", "parts": [part]}, "en"))
        self.assertTrue(draw.problem({"kind": "branch", "parts": ["Test?", "Yes :: Pass"]}, "en"))

    def test_feedback_by_option(self):
        c = self.change("visual: branch | What is the base? | 100 :: Percent | 1000 :: Per thousand\n"
                        "mistake: 10 of every 1,000 | illustration | Check the base :: coin Every hundred")
        self.assertFalse(c.problems, c.problems)
        q = c.questions["percentage-e1"]
        self.assertNotIn("Every hundred", str(study.public(q)))
        self.assertNotIn("What is the base?", str(study.public(q)))
        s = study.Study(self.folder, self.clock)
        r = s.answer(q["id"], ["10 of every 1,000"], 18, "class")
        self.assertFalse(r["right"])
        self.assertTrue(r["targeted"])
        self.assertIn("Every hundred", r["visual"])
        self.assertIn("What is the base?", s.answer(q["id"], given(q), 15, "again")["visual"])
        self.assertIn("What is the base?", study.feedback_visual(q, ["Always exactly 10"], "en")["visual"])
        self.assertEqual(study.feedback_visual(c.questions["percentage-e2"], [], "en"), {})

    def test_invalid_feedback(self):
        for bad in ["mistake: absent | steps | A | B", "visual: illustration | Test :: unknown Bad",
                    "visual: picture | 1 Nose", "visual: steps | A | B\nvisual: steps | C | D"]:
            with self.subTest(bad=bad):
                path = self.folder / "5-questions/M01.txt"
                old = path.read_text("utf8")
                self.assertTrue(self.change(bad).problems)
                path.write_text(old, encoding="utf8")

    def test_exam_feedback_after_submission(self):
        for x in self.study.c.classes_in_order():
            if x["id"].startswith("M01"):
                self.read(x["id"])
        part = exam.start(self.study, "M01")
        q = next(self.study.c.questions[x["id"]] for x in part["questions"] if x["type"] == "one")
        q["wrong"][0]["visual"] = {"kind": "steps", "parts": ["Look at the base", "Check the units"]}
        self.assertNotIn("visual", str(study.public(q)))
        data = {"exam": part["exam"], "part": part["part"], "answers": {q["id"]: {"given": given(q, False), "seconds": 16}},
                "later": [], "on": 0}
        done = exam.send(self.study, data)
        result = exam.result(self.study, done["exam"], done["part"])
        item = next(x for x in result["answers"] if x["id"] == q["id"])
        self.assertIn("Look at the base", item["visual"])


if __name__ == "__main__":
    unittest.main()
