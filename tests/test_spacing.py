"""Fractional review intervals and local activity tracking."""
import json
import unittest
from datetime import datetime, timedelta, timezone

from study_help import WithCourse, given
from parts import engine, activity

START = datetime.fromisoformat("2027-01-04T09:00:00-03:00")


def visit(n, active=420):
    return dict(sessionId="session-1", attemptId=f"attempt-{n}", startedAt=START.isoformat(),
                elapsed=1200, active=active)


class Spacing(WithCourse):
    def test_exact_threshold_and_utc(self):
        x = engine.KT()
        x.last_day = START.toordinal()
        x.score, x.half_life, x.answered = .92, 5, True
        x.schedule(START, "curve")
        self.assertAlmostEqual((x.deadline - START).total_seconds() / 3600, 31.56, places=2)
        day = x.last_day + 1
        x.now = x.deadline - timedelta(seconds=1)
        self.assertGreater(x.recall(day), .80)
        x.now = x.deadline.astimezone(timezone(timedelta(hours=7)))
        self.assertAlmostEqual(x.recall(day), .80)
        self.assertFalse(engine.review({"a": x}, day - 1, 10))
        self.assertTrue(engine.review({"a": x}, day, 10), "the review is open the whole day in which this moment falls")
        self.assertEqual(engine.interval(.80, 8), timedelta(days=1))
        self.assertEqual(engine.interval(.98, 1000), timedelta(days=60))

    def test_old_schedule_until_independent_answer(self):
        self.read("M01-C01")
        s = self.study
        old = engine.next_days(s.replay())
        self.day(1)
        s.page("M01-C01", 1, 420, visit(1))
        self.assertEqual(engine.next_days(s.replay()), old)
        q = s.c.questions["percentage-e1"]
        s.answer(q["id"], given(q), 23, "class", True, visit(2, 23))
        self.assertIsNone(s.replay()["percentage"].deadline)
        self.day(2)
        for _ in range(2):
            s.answer(q["id"], given(q), 23, "class", False, visit(3, 23))
        self.assertEqual(len([e for e in s.c.history if e.get("attemptId") == "attempt-3"]), 1)
        self.assertIsNotNone(s.state()["kts"]["percentage"]["nextAt"])

    def test_pause_snapshot_and_retries(self):
        s = self.study
        d = {**visit(1), "class": "M01-C01", "page": 1, "kind": "reading", "seq": 2, "state": "pause"}
        s.activity(d)
        s.activity({**d, "seq": 1, "active": 0})
        self.assertFalse(s.done())
        s.activity({**d, "seq": 3, "state": "finish"})
        s.activity({**d, **visit(2, 21), "kind": "feedback", "state": "complete"})
        row = json.loads(self.text("activity.json"))["session-1"]
        self.assertEqual(row["active"], 441)
        self.assertEqual(row["visits"]["attempt-1"]["elapsed"], 1200)
        for _ in range(2):
            s.page("M01-C01", 1, 1200, visit(1))
        self.assertEqual([e["seconds"] for e in s.c.history], [420])
        state = s.state()
        self.assertEqual(state["dash"]["gym"]["n"], 0, "a careful reader on the first page: nobody knows yet how this student reads")
        self.assertEqual(state["lessonTimes"]["M01-C01"]["active"], 441)

    def test_concept_pace_and_success(self):
        page = dict(type="page", topic="a", expected=100, seconds=5, page=1, attemptId="p", **{"class": "A"})
        rows = [page]
        self.assertEqual(activity.checks(rows, {}), {"a"})
        rows.append(dict(page, page=2, seconds=90, attemptId="q"))
        self.assertEqual(activity.checks(rows, {}), set())
        rows.append(dict(type="answer", place="class", question="a-e1", right=True, assisted=True, at=START.isoformat()))
        rows.append(dict(page, page=3, seconds=2, attemptId="r"))
        rows.append(dict(page, page=4, seconds=2, attemptId="s"))
        rows.append(dict(page, page=5, seconds=2, attemptId="t"))
        self.assertIn("a", activity.checks(rows, {}))
        rows.append(dict(rows[2], assisted=False))
        self.assertFalse(activity.checks(rows, {}))

    def test_slow_is_only_slow_for_this_student(self):
        page = lambda n, seconds, topic="a": dict(type="page", topic=topic, expected=25, seconds=seconds, page=n, attemptId=f"p{n}", **{"class": topic})
        careful = [page(n, 70, f"k{n}") for n in range(1, 13)]
        self.assertEqual(activity.checks(careful, {}), set(), "70 seconds on every page is how this student reads")
        self.assertEqual(activity.checks([*careful, page(20, 400)], {}), {"a"}, "and this page took much longer")
        self.assertEqual(activity.checks([page(1, 400)], {}), set(), "the very first page")
        self.assertEqual(activity.checks([*careful, page(20, 12)], {}), {"a"}, "12 seconds are a quick look, for somebody who needs 70")

    def test_one_day_and_no_reset(self):
        def event(i, **changes):
            return dict(dict(at=(START + timedelta(minutes=i)).isoformat(), type="answer", question="x-m1",
                             place="review", seconds=30, expected=30, right=True), **changes)
        rows = [event(0), event(5, question="x-h1")]
        x = engine.replay(rows)["x"]
        self.assertEqual(x.right_days, 1)
        rows.extend([event(6, place="again"), event(7, assisted=True), event(8, diagnostic=True)])
        self.assertEqual(engine.replay(rows)["x"].deadline, x.deadline)
        self.assertEqual(engine.study_day("2027-01-05T03:59:59-03:00"), START.toordinal())


if __name__ == "__main__":
    unittest.main()
