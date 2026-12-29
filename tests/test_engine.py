"""The mastery formula: the example of the plan, day by day, and every rule on its own."""
import random
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugin/skills/from-zero-to-hero" / "scripts"))
from parts import engine                                                    # noqa: E402

START = datetime(2027, 1, 4, 19, 0)
DAY0 = engine.study_day(START.isoformat())
EXPECTED = {"e": 13, "m": 27, "h": 45}


def page(day, topic, seconds=24, expected=24, **more):
    at = START + timedelta(days=day)
    return {"at": at.isoformat(), "type": "page", "topic": topic, "seconds": seconds, "expected": expected, **more}


def answer(day, question, right=True, place="review", pace=1, minutes=1, **more):
    """`pace` = how many times the expected seconds."""
    expected = EXPECTED[question.rsplit("-", 1)[1][0]]
    at = START + timedelta(days=day, minutes=minutes)
    line = {"at": at.isoformat(), "type": "answer", "place": place, "question": question, "right": right,
            "seconds": expected * pace, "expected": expected, **more}
    if place == "exam":
        line.setdefault("exam", "M01-exam1")
    return line


def final_check(day, k="a", right=(True, True, True)):
    return [answer(day, f"{k}-{q}", ok, minutes=i + 1) for i, (q, ok) in enumerate(zip(("m3", "h3", "h4"), right))]


def mastered(k="a"):
    """A KT that is mastered on day 6 without an error."""
    return [page(0, k), answer(0, f"{k}-e1", place="class"), answer(1, f"{k}-m1"), answer(2, f"{k}-h1"), *final_check(6, k)]


class DayByDay(unittest.TestCase):
    """The table in Module 6 of the plan."""
    LINES = [  # day, answers, recall before, score after, right days, next day
        (0, [page(0, "a"), answer(0, "a-e1", place="class")], None, 51, 0, 1),
        (1, [answer(1, "a-m1")], 45, 80, 1, 2),
        (2, [answer(2, "a-h1", False, picked="self")], 74, 46, 0, 3),
        (3, [answer(3, "a-h2")], 41, 81, 1, 4),
        (4, [answer(4, "a-h1")], 74, 94, 2, 8),
        (8, final_check(8), 79, 98, 3, 17),
        (17, [answer(17, "a-h2")], 80, 96, 3, 33)]

    def test_all_seven_lines(self):
        history = []
        for day, lines, before, after, right_days, following in self.LINES:
            with self.subTest(day=day):
                if before is not None:
                    self.assertEqual(round(100 * engine.replay(history)["a"].recall(DAY0 + day)), before, "recall before")
                history += lines
                x = engine.replay(history)["a"]
                self.assertEqual(round(100 * x.score), after, "score after")
                self.assertEqual(min(3, x.right_days), right_days, "right days")
                self.assertEqual(engine.next_days({"a": x})["a"] - DAY0, following, "next review")
        x = engine.replay(history)["a"]
        self.assertEqual(x.mastered - DAY0, 8)
        self.assertEqual(x.status(DAY0 + 17), "mastered")
        self.assertEqual(x.status(DAY0 + 40), "refresh")                    # too long without a review

    def test_picture_of_the_memory(self):
        want = [51, 80, 46, 81, 94, 90, 86, 83, 98, 96, 94, 92, 89, 88, 86, 84, 82, 96, 95, 94, 93]
        lines = [x for _, answers, *_ in self.LINES for x in answers]
        got = [round(100 * engine.replay(lines, until=DAY0 + d)["a"].recall(DAY0 + d)) for d in range(21)]
        self.assertEqual(got, want)

    def test_without_errors(self):
        history, day, asked = [page(0, "a"), answer(0, "a-e1", place="class")], 0, 1
        while True:
            x = engine.replay(history)["a"]
            if x.mastered:
                break
            day = engine.next_days({"a": x})["a"] - DAY0
            levels = x.next_levels(DAY0 + day)
            history += [answer(day, f"a-{level[0]}{i + 1}", minutes=i + 1) for i, level in enumerate(levels)]
            asked += len(levels)
        self.assertEqual((day, asked), (6, 6))


class Days(unittest.TestCase):
    def test_new_day_at_4(self):
        same = lambda a, b: engine.study_day(a) == engine.study_day(b)
        self.assertTrue(same("2027-01-04T23:50:00", "2027-01-05T00:10:00"))
        self.assertTrue(same("2027-01-04T04:00:00", "2027-01-05T03:59:59"))
        self.assertFalse(same("2027-01-05T03:59:59", "2027-01-05T04:00:00"))

    def test_one_day_is_one_right_day(self):
        many = [answer(1, f"a-m{i}", minutes=i) for i in range(1, 6)]
        self.assertEqual(engine.replay(many)["a"].right_days, 1)

    def test_one_error_spoils_the_day(self):
        x = engine.replay([answer(1, "a-m1"), answer(1, "a-m2", False, minutes=2)])["a"]
        self.assertEqual((x.right_days, x.wrong_days), (0, 1))

    def test_easy_is_not_enough(self):
        self.assertEqual(engine.replay([answer(d, "a-e1") for d in (1, 2, 3)])["a"].right_days, 0)

    def test_class_never_counts(self):
        x = engine.replay([answer(d, "a-m1", place="class") for d in (1, 2, 3, 4)])["a"]
        self.assertEqual((x.right_days, x.mastered), (0, None))

    def test_again_never_counts(self):
        wrong = [answer(1, "a-m1", False)]
        self.assertEqual(engine.replay(wrong)["a"].score, engine.replay(wrong + [answer(1, "a-m1", place="again", minutes=5)])["a"].score)


class FinalCheck(unittest.TestCase):
    def test_passed(self):
        x = engine.replay(mastered())["a"]
        self.assertEqual((x.mastered - DAY0, x.right_days), (6, 3))

    def test_one_error(self):
        lines = mastered()[:-3] + final_check(6, right=(True, True, False))
        x = engine.replay(lines)["a"]
        self.assertEqual((x.mastered, x.right_days), (None, 1))

    def test_three_questions_are_needed(self):
        x = engine.replay(mastered()[:-1])["a"]
        self.assertEqual((x.mastered, x.right_days, x.status(DAY0 + 6)), (None, 2, "almost"))

    def test_exams_alone_never_give_it(self):
        x = engine.replay([answer(d, f"a-{'mh'[d % 2]}{d}", place="exam", exam=f"M01-exam{d}") for d in range(1, 30)])["a"]
        self.assertEqual((x.mastered, x.right_days), (None, 2))

    def test_never_back_to_zero(self):
        x = engine.replay(mastered() + [answer(15, "a-m1", False)])["a"]
        self.assertEqual(x.status(DAY0 + 15), "refresh")
        x = engine.replay(mastered() + [answer(15, "a-m1", False), answer(16, "a-m2"), answer(17, "a-h2")])["a"]
        self.assertEqual(x.status(DAY0 + 17), "mastered")


class Time(unittest.TestCase):
    def test_fast_and_right(self):
        slow, fast = (engine.replay([page(0, "a"), answer(1, "a-m1", pace=p)])["a"] for p in (1, .1))
        self.assertGreater(slow.score, fast.score)
        self.assertEqual((slow.right_days, fast.right_days), (1, 0))

    def test_fast_and_wrong_loses_less(self):
        normal, fast = (engine.replay([page(0, "a"), answer(1, "a-m1", False, pace=p)])["a"].score for p in (1, .1))
        self.assertGreater(fast, normal)

    def test_very_slow_comes_back_sooner(self):
        normal, slow = (engine.replay([page(0, "a"), answer(0, "a-e1", place="class"), answer(1, "a-m1"), answer(2, "a-h1", pace=p)])["a"]
                        for p in (1, 3))
        self.assertEqual(normal.score, slow.score)
        self.assertLess(slow.wait, normal.wait)

    def test_page_only_opened(self):
        read, opened = (engine.replay([page(0, "a", seconds=s)])["a"] for s in (24, 2))
        self.assertEqual((read.score, opened.score), (.30, .20))
        self.assertEqual(opened.next_levels(DAY0 + 1)[0], "easy")

    def test_own_speed(self):
        """A slow reader is slow at first. After 20 pages this is the normal speed."""
        s = engine.Speed()
        self.assertEqual([s.page(75, 24) for _ in range(20)], ["slow"] * 20)
        self.assertEqual(s.page(75, 24), "normal")
        self.assertEqual(s.page(2, 24), "fast")

    def test_expected_seconds(self):
        self.assertEqual(engine.expected_seconds(238), 60)
        self.assertEqual(engine.expected_seconds(119, "medium", diagram=True), 30 + 15 + 10)


class MixedQuestions(unittest.TestCase):
    BASE = [page(0, k) for k in "abc"] + [answer(0, f"{k}-e1", place="class", minutes=i) for i, k in enumerate("abc", 1)]

    def after(self, *lines):
        return engine.replay(self.BASE + list(lines))

    def test_right(self):
        """The main KT gets everything, the others half and no right day."""
        kts, one = self.after(answer(1, "a-h1", kts=["a", "b"])), self.after(answer(1, "a-h1"))
        self.assertEqual(kts["a"].score, one["a"].score)
        self.assertTrue(one["b"].recall(DAY0 + 1) < kts["b"].score < kts["a"].score)
        self.assertEqual((kts["a"].right_days, kts["b"].right_days), (1, 0))

    def test_wrong(self):
        """Only the KT behind the option loses."""
        kts, before = self.after(answer(1, "a-h1", False, kts=["a", "b", "c"], picked="b")), self.after()
        now = DAY0 + 1
        self.assertLess(kts["b"].recall(now), before["b"].recall(now))
        self.assertEqual(kts["b"].wrong_days, 1)
        for k in "ac":
            self.assertEqual(kts[k].recall(now), before[k].recall(now))
            self.assertEqual(kts[k].wrong_days, 0)

    def test_wrong_without_a_name(self):
        """`self` = the error belongs to the main KT."""
        kts = self.after(answer(1, "a-h1", False, kts=["a", "b"], picked="self"))
        self.assertEqual((kts["a"].wrong_days, kts["b"].wrong_days), (1, 0))

    def test_final_check_of_another_kt(self):
        """In a final check, an error that belongs to another KT does not count."""
        lines = mastered()[:-1] + [answer(6, "a-h4", False, kts=["a", "b"], picked="b", minutes=3), answer(6, "a-m4", minutes=4)]
        kts = self.after(*[x for x in lines if x["at"] > self.BASE[-1]["at"]])
        self.assertIsNotNone(kts["a"].mastered)

    def test_question_about_one_kt(self):
        """The confused KT loses half, and the engine counts the confusion."""
        lines = [answer(d, "a-m1", False, picked="b") for d in (1, 2)]
        kts, before = self.after(*lines), self.after()
        self.assertEqual(kts["a"].confused, {"b": 2})
        self.assertTrue(kts["a"].score < kts["b"].score < before["b"].score)
        self.assertEqual(kts["b"].wrong_days, 0)


class Exams(unittest.TestCase):
    def mark(self, *lines):
        return engine.mastery(engine.replay(list(lines)), ["a"], DAY0 + 30)["kts"]["a"]["exam"]

    def test_marks(self):
        right, wrong = answer(9, "a-m4", place="exam"), answer(9, "a-h4", False, place="exam", minutes=2)
        self.assertIsNone(self.mark(answer(1, "a-m1")))
        self.assertEqual(self.mark(right), "right")
        self.assertEqual(self.mark(right, wrong), "wrong")
        self.assertEqual(self.mark(wrong, answer(9, "a-m4", place="exam", minutes=3)), "wrong")
        self.assertEqual(self.mark(right, wrong, answer(12, "a-m5", place="exam", exam="M01-retake1")), "right")

    def test_everything_comes_back_before_the_exam(self):
        names = [f"k{i}" for i in range(30)]
        kts, exam = engine.replay([line for k in names for line in mastered(k)]), DAY0 + 40
        for x in kts.values():
            x.wait = 60                                                     # without the exam: day 66
        days = engine.next_days(kts, exam)
        self.assertTrue(all(exam - 14 <= d < exam for d in days.values()), days)
        self.assertLessEqual(max(list(days.values()).count(d) for d in days.values()), 4)

    def test_void(self):
        """A question had an error: its answers up to then do not count."""
        lines = [answer(1, "a-m1", False), answer(3, "a-m1")]
        fixed = {"a-m1": (START + timedelta(days=2)).isoformat()}
        self.assertEqual(engine.replay(lines)["a"].wrong_days, 1)
        self.assertEqual(engine.replay(lines, fixed)["a"].wrong_days, 0)
        self.assertEqual(engine.replay(lines, fixed)["a"].right_days, 1)


class Plans(unittest.TestCase):
    def test_goal_of_the_day(self):
        kts = engine.replay([x for i in range(40) for x in (page(0, f"k{i}"), answer(0, f"k{i}-e1", i % 3 > 0, place="class"))])
        for goal in (15, 30, 45):
            today = engine.review(kts, DAY0 + 1, goal)
            self.assertLessEqual(sum(len(levels) for _, levels in today), goal)
            recall = [kts[k].recall(DAY0 + 1) for k, _ in today]
            self.assertEqual(recall, sorted(recall), "the weakest comes first")
        self.assertEqual(engine.review(kts, DAY0, 30), [], "new KTs come one day after their class")

    def test_class_only_after_a_short_review(self):
        self.assertTrue(engine.room_for_a_class(21, 30))
        self.assertFalse(engine.room_for_a_class(22, 30))

    def test_real_cause(self):
        needs, today = {"a": ["base"]}, DAY0 + 2
        lines = [page(0, "base"), answer(0, "base-e1", False, place="class"), answer(1, "a-m1", False), answer(2, "a-m2", False)]
        self.assertEqual(engine.cause("a", engine.replay(lines), needs, today), "base")
        self.assertIsNone(engine.cause("a", engine.replay(lines[:3]), needs, today), "one wrong day is not enough")
        strong = lines[2:] + mastered("base")
        self.assertIsNone(engine.cause("a", engine.replay(strong), needs, DAY0 + 6), "the base is strong")


class Safe(unittest.TestCase):
    def test_same_history_same_result(self):
        lines = mastered() + mastered("b") + [answer(9, "a-m4", False, place="exam", picked="b")]
        want = engine.mastery(engine.replay(lines), ["a", "b", "c"], DAY0 + 12)
        for seed in range(5):
            mixed = random.Random(seed).sample(lines, len(lines))
            self.assertEqual(engine.mastery(engine.replay(mixed), ["a", "b", "c"], DAY0 + 12), want)
        self.assertEqual(want["kts"]["c"]["status"], "new")

    def test_any_history(self):
        """200 random histories: no error, and all numbers stay inside their limits."""
        rnd, names = random.Random(7), ["a", "b", "c", "d"]
        for _ in range(200):
            lines = []
            for _ in range(rnd.randint(1, 60)):
                k, day = rnd.choice(names), rnd.randint(0, 90)
                if rnd.random() < .2:
                    lines.append(page(day, k, seconds=rnd.choice((0, 1, 24, 500))))
                    continue
                more = {"kts": rnd.sample(names, 3)} if rnd.random() < .3 else {}
                if more:
                    k = more["kts"][0]
                lines.append(answer(day, f"{k}-{rnd.choice('emh')}{rnd.randint(1, 5)}", rnd.random() < .6, rnd.choice(("class", "review", "exam", "again")),
                                    rnd.choice((.05, 1, 4)), rnd.randint(0, 600), picked=rnd.choice((*names, "self", "gone")), **more))
            kts = engine.replay(lines)
            m = engine.mastery(kts, names, DAY0 + 91, DAY0 + 100)
            engine.review(kts, DAY0 + 91, 30, DAY0 + 100)
            for x in m["kts"].values():
                self.assertTrue(0 <= x["recall"] <= .99 and 0 <= x["score"] <= .98 and 0 <= x["right_days"] <= 3)
            self.assertTrue(all(1 <= x.wait <= 60 and x.half_life >= 2 and x.recall(DAY0 + 91) <= x.score for x in kts.values()))
            some, least, most = engine.remembered(list(kts.values()), DAY0 + 91)
            self.assertTrue(0 <= least <= some <= most <= len(kts))


if __name__ == "__main__":
    unittest.main()
