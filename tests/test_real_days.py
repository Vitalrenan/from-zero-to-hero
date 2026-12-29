"""Days of study with the clock of a real computer: every line has a time zone, and the student comes back at another minute every day."""
import json
import unittest
from datetime import datetime, timedelta, timezone

from study_help import WithCourse, given
from parts import activity, engine, exam, gym, study
from parts.files import Course

HOME = timezone(timedelta(hours=-3))


class RealDays(WithCourse):
    def setUp(self):
        super().setUp()
        self.n = 0
        self.to(1, 19)
        self.open()

    def open(self):
        self.study = study.Study(self.folder, lambda: self.at)

    def to(self, day, hour, minute=0):
        self.at = datetime(2027, 1, 3, hour, minute, tzinfo=HOME) + timedelta(days=day)

    def visit(self, active, **more):
        self.n += 1
        return {"sessionId": f"session-{self.at:%Y%m%d}", "attemptId": f"attempt-{self.n:04}", "startedAt": self.at.isoformat(), "elapsed": active, "active": active, **more}

    def look(self, cid, n, seconds, state="finish", **more):
        """The page is open for so many seconds. Returns the visit."""
        v = {**self.visit(seconds), "class": cid, "page": n, "kind": "reading", "state": state, "seq": 2, **more}
        self.at += timedelta(seconds=seconds)
        self.study.activity(v)
        return v

    def turn(self, cid, n, seconds=24):
        self.study.page(cid, n, seconds, self.look(cid, n, seconds))

    def read(self, cid, seconds=24, pages=None):
        for n in pages or range(1, sum(len(ch["topics"]) for ch in self.study.c.classes[cid]["chapters"]) + 1):
            self.turn(cid, n, seconds)
        self.study.activity({**self.visit(1), "class": cid, "kind": "lesson", "state": "complete", "seq": 2})

    def answer(self, qid, right=True, place="review", seconds=25, wrong=None, **more):
        self.at += timedelta(seconds=seconds)
        return self.study.answer(qid, given(self.study.c.questions[qid], right, wrong), seconds, place, timing=self.visit(seconds), **more)

    def list(self):
        return [q["id"] for q in self.study.round()["questions"]]

    def review(self):
        done = []
        while some := self.list():
            self.answer(some[0], seconds=20)
            done.append(some[0])
        return done


class TheListOfToday(RealDays):
    def test_the_same_hour_as_yesterday(self):
        """Yesterday at 19:03, today at 18:40: the review is there. It is the same list from 4 in the morning to 4 at night."""
        self.read("M01-C01")
        self.to(2, 3, 59)
        self.assertEqual(self.list(), [], "still the evening before")
        lists = set()
        for hour, minute in ((4, 0), (9, 0), (18, 40), (19, 0), (19, 30), (23, 59)):
            self.to(2, hour, minute)
            lists.add(tuple(self.list()))
        self.to(3, 3, 30)
        lists.add(tuple(self.list()))
        self.assertEqual(len(lists), 1)
        self.assertGreater(len(lists.pop()), 3)

    def test_the_goal_of_the_day(self):
        """Concepts of the morning and of the evening are due tomorrow. They do not come as two reviews with a goal each."""
        self.study.change(goal=15)
        self.to(1, 9)
        self.read("M01-C01")
        self.to(1, 18)
        self.read("M01-C02", 1)
        self.read("M01-C03", 1)
        self.to(2, 11)
        first = [self.list()[0]]
        self.answer(first[0])
        self.open()                                                         # the window of the server was closed in the middle
        first += self.review()
        waits = self.study.deferred
        self.to(2, 20)
        self.open()
        self.assertEqual(self.review(), [])
        self.assertLessEqual(len(first), 15)
        self.assertGreater(waits, 0)
        self.assertEqual(self.study.deferred, waits, "what does not fit is counted once, and nothing else changes it")
        self.to(3, 11)
        self.assertGreater(len(self.review()), 0, "the rest comes on the next day")

    def test_an_answer_with_the_page_open(self):
        """The question was open while the clock went on. The answer counts."""
        self.study.change(goal=15)
        self.to(1, 9)
        self.read("M01-C01")
        self.to(1, 18)
        self.read("M01-C02", 1)
        self.to(2, 17, 57)
        for _ in range(4):
            self.answer(self.list()[0], seconds=20)
        q = self.list()[0]
        self.to(2, 18, 1)
        r = self.answer(q, seconds=100)
        self.assertEqual((r["place"], r["assisted"]), ("review", False))
        r = self.answer(q)
        self.assertEqual((r["place"], r["assisted"]), ("again", True), "the second time on one day is no new evidence")

    def test_an_answer_after_the_night(self):
        """Opened before 4 a.m., sent after it: it still counts. A page that was open for days asks about something that is not due."""
        self.read("M01-C01", pages=[1])
        self.to(3, 3, 50)
        q = self.list()[0]
        self.to(3, 4, 10)
        self.assertEqual(self.answer(q)["place"], "review")
        other = next(x["id"] for x in self.study.c.questions.values() if x["id"].startswith("percentage-m") and x["id"] not in self.study.asked())
        self.to(3, 23)
        self.assertEqual(self.answer(other)["place"], "review", "still due today")
        self.to(4, 9)
        self.assertEqual(self.list(), [])
        late = next(x["id"] for x in self.study.c.questions.values() if x["id"].startswith("percentage-") and not x["exam"] and x["id"] not in (q, other))
        self.assertEqual(self.answer(late)["place"], "again")

    def test_reasons_and_days(self):
        self.read("M01-C01")
        k = self.study.state()["kts"]["percentage"]
        self.assertEqual((k["next"], k["reason"]), ("2027-01-05", "reading"))
        self.to(2, 10)
        self.answer("percentage-e1", False)
        k = self.study.state()["kts"]["percentage"]
        self.assertEqual((k["next"], k["reason"]), ("2027-01-06", "error"))
        self.to(9, 10)
        self.assertEqual(self.study.state()["kts"]["percentage"]["next"], "2027-01-12", "not a day in the past")


class PracticeAndReview(RealDays):
    def practise(self, r, right=True, most=9):
        """Follows the offers after an answer. Returns the questions."""
        out = []
        while (q := r["practice"]["question"]) and len(out) < most:
            out.append(q["id"])
            r = self.answer(q["id"], right, place="class")
        return out

    def test_practice_leaves_the_review_alone(self):
        self.read("M01-C01", pages=[1])
        self.to(2, 10)
        first, second = self.list()
        some = self.practise(self.answer(first))
        self.assertGreater(len(some), 1)
        self.assertNotIn(second, some)
        self.assertEqual(self.list(), [second])
        self.assertEqual(self.answer(second)["place"], "review")
        self.assertEqual(self.study.replay()["percentage"].right_days, 1)

    def test_practice_leaves_the_final_check_alone(self):
        self.read("M01-C01", pages=[1])
        for day in (2, 4):
            self.to(day, 10)
            self.review()
        x = self.study.replay()["percentage"]
        self.assertEqual(x.right_days, 2)
        self.at = datetime.combine(x.deadline.astimezone(HOME).date(), datetime.min.time().replace(hour=10), HOME)
        check = self.list()
        self.assertEqual(len(check), 3)
        self.assertFalse(set(self.practise(self.answer(check[0]))) & set(check))
        self.assertEqual(len(self.list()), 2)
        self.review()
        self.assertEqual(self.study.replay()["percentage"].right_days, 3)

    def test_practice_leaves_the_next_pages_alone(self):
        """An exercise of a page that comes later is not asked before it."""
        later = {q for x in self.study.c.classes.values() for ch in x["chapters"] for t in ch["topics"] for q in t.get("exercise", ())}
        self.assertGreater(len(later), 3)
        for cid in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(cid)
        some = set()
        for k in list(self.study.kts)[:6]:
            easy = [x["id"] for x in self.study.c.questions.values() if x["id"].startswith(f"{k}-e")]
            for q, right in ((easy[-1], False), (easy[0], True)):           # after an error the easy ones come first
                done = {e["question"] for e in self.study.c.history if e["type"] == "answer"} | {q}
                offers = self.practise(self.answer(q, right, place="class"))
                self.assertFalse(set(offers) & later - done, q)
                some |= set(offers)
        self.assertGreater(len(some), 8)

    def test_practice_does_not_move_the_review_back(self):
        """A question right after the explanation says little about tomorrow. An error says more."""
        self.read("M01-C01", pages=[1])
        self.to(2, 10)
        self.review()
        before = self.study.replay()["percentage"].deadline
        q = next(x["id"] for x in self.study.c.questions.values() if x["id"].startswith("percentage-m") and not x["exam"] and x["id"] not in self.study.asked())
        copy = list(self.study.c.history)
        self.answer(q, place="class")
        self.assertEqual(self.study.replay()["percentage"].deadline, before)
        self.study.c.history = copy
        self.answer(q, False, place="class")
        self.assertLess(self.study.replay()["percentage"].deadline, before)

    def test_practice_on_a_free_day(self):
        self.read("M01-C01", pages=[1])
        day = 2
        self.to(day, 10)
        while self.review():
            day += 1
            self.to(day, 10)
        before = self.study.replay()["percentage"].deadline
        some = [x["id"] for x in self.study.c.questions.values() if x["id"].startswith("percentage-") and not x["exam"] and x["id"] not in {e.get("question") for e in self.study.c.history}]
        self.answer(some[0], place="class")
        self.assertEqual(self.study.replay()["percentage"].deadline, before, "right: the review stays where it was")
        self.answer(some[1], False, place="class")
        self.assertLess(self.study.replay()["percentage"].deadline, before, "wrong: it comes nearer")

    def test_help(self):
        """The page with the explanation was open: the answer is practice, also when the page was loaded again and does not say it any more."""
        self.read("M01-C01", pages=[1])
        self.to(2, 10)
        q = self.list()[0]
        self.study.activity({**self.visit(3), "question": q, "place": "review", "kind": "answer", "state": "pause", "seq": 1, "assisted": True})
        self.open()
        r = self.answer(q)
        self.assertEqual((r["assisted"], r["practice"]["reason"]), (True, "solo"))
        self.assertEqual(self.study.replay()["percentage"].right_days, 0)
        self.assertFalse(self.answer(self.list()[0])["assisted"], "the next question starts without help")

    def test_the_doubt_is_over(self):
        """A question with many ideas went wrong and nobody knows why. One easy question clears it up, and then the student goes on where they were."""
        for cid in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(cid)
        for q in ("percentage-m1", "percentage-m2"):
            self.answer(q, place="class")
        self.assertEqual(engine.difficulty(self.study.c.history, {})["percentage"].level, "hard")
        r = self.study.answer("percentage-h1", [], 21, "class", timing=self.visit(21))
        self.assertEqual((r["practice"]["reason"], r["practice"]["question"]["level"]), ("verify", "easy"))
        r = self.answer(r["practice"]["question"]["id"], place="class")
        self.assertNotEqual(r["practice"]["reason"], "verify")
        self.assertEqual(r["practice"]["target"], "hard")

    def test_an_exam_that_waits(self):
        """Its questions are in no practice, no quick question and, while there are others, in no review. Handed in, it is as it was made."""
        for cid in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(cid)
        for part in range(2):
            self.to(2 + part, 10)
            p = exam.start(self.study, "M01")
            exam.send(self.study, {"exam": p["exam"], "part": p["part"], "answers": {}})
        self.to(6, 10)
        p = exam.start(self.study, "M01")
        self.assertEqual(p["kind"], "retake")
        mine = [q["id"] for q in p["questions"]]
        self.assertTrue(any(not self.study.c.questions[q]["exam"] for q in mine), "a retake takes normal questions, too")
        self.assertEqual(exam.waiting(self.study), set(self.study.c.exams[-1]["parts"][0]["questions"]) | {q for x in self.study.c.exams[-1]["parts"][1:] for q in x["questions"]})
        seen = set()
        for k in dict.fromkeys(q.rsplit("-", 1)[0] for q in mine):
            q = next((x["id"] for x in self.study.c.questions.values() if x["id"].startswith(f"{k}-e") and x["id"] not in mine and not x["exam"]), None)
            if q:
                seen |= set(self.practise(self.answer(q, place="class")))
        self.assertGreater(len(seen), 10)
        self.assertFalse(seen & set(mine))
        room = gym.Gym(self.study, self.study.replay())
        some = {q["id"] for k in room.now.read & set(self.study.kts) for q in room.step(k)[1]}
        self.assertGreater(len(some), 5)
        self.assertFalse(some & set(mine), "nor in the gym")
        self.assertFalse(any("q" in room.error(k) for k in room.errors if room.errors[k][0]["question"] in mine), "an old error does not show its solution now")
        again = exam.start(self.study, "M01")
        self.assertEqual([q["id"] for q in again["questions"]], mine)
        for _ in range(len(self.study.c.exams[-1]["parts"])):
            p = exam.start(self.study, "M01")
            answers = {q["id"]: {"given": given(self.study.c.questions[q["id"]]), "seconds": 20} for q in p["questions"]}
            done = exam.send(self.study, {"exam": p["exam"], "part": p["part"], "answers": answers})
            r = exam.result(self.study, done["exam"], done["part"])
            self.assertEqual(r["right"], r["of"])
        self.assertEqual(exam.waiting(self.study), set())


class Reading(RealDays):
    def check(self):
        return self.study.state()["dash"]["gym"]["why"].get("check")

    def test_back_and_forward(self):
        """20 seconds, a page back, 2 seconds more: this page was read for 22 seconds."""
        self.look("M01-C01", 1, 20)
        self.turn("M01-C01", 1, 2)
        e = self.study.c.history[0]
        self.assertEqual((e["seconds"], e["active"]), (22, 2))
        self.assertIsNone(self.check())
        self.assertEqual(self.study.state()["lessonTimes"]["M01-C01"]["active"], 22, "and every second counts once")

    def test_a_short_look_on_the_next_day(self):
        self.turn("M01-C01", 1, 24)
        self.to(2, 9)
        self.turn("M01-C01", 1, 2)
        self.assertEqual(activity.checks(self.study.c.history, {}), set())

    def test_only_opened(self):
        self.turn("M01-C01", 1, 2)
        self.assertEqual(self.check(), 1)
        self.assertTrue(self.study.replay()["percentage"].easy_first)
        first = self.study.replay()["percentage"].deadline
        self.at += timedelta(hours=2)
        self.turn("M01-C01", 1, 30)
        x = self.study.replay()["percentage"]
        self.assertEqual((x.score, x.easy_first, x.deadline), (.30, False, first), "read now, and the review stays on its day")
        self.assertIsNone(self.check())


    def test_a_class_from_before(self):
        """It was read when pages had no clock yet. Who opens one of its pages again has not started it again."""
        self.PROGRESS = True
        for name in ("money-basics", "el-corazon", "independencia-do-brasil"):
            for named in (False, True):                                     # version 1.2 wrote the class into every line, the first courses did not
                with self.subTest(name, named=named):
                    self.NAME = name
                    self.setUp()
                    if named:
                        lines = [json.loads(x) for x in self.text("history.jsonl").splitlines()]
                        lines = [{**x, "class": self.study.kts[x["topic"]]["home"], "page": 1} if x["type"] == "page" else x for x in lines]
                        (self.folder / "progress/history.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), "utf-8")
                        self.open()
                    before = self.study.state()
                    self.assertGreater(len(before["done"]), 3)
                    self.turn(before["done"][1], 1)
                    after = self.study.state()
                    self.assertEqual((after["done"], after["now"], after["exams"]["modules"]["M01"]["ready"]), (before["done"], before["now"], True))
                    for n in range(1, sum(len(ch["topics"]) for ch in self.study.c.classes[before["now"]]["chapters"]) + 1):
                        self.turn(before["now"], n)
                    self.assertEqual(self.study.state()["now"], before["now"], "a new class is over at its last page, not before")
                    self.read(before["now"])
                    self.assertNotEqual(self.study.state()["now"], before["now"])


    def test_only_looking(self):
        """Who opens all old pages again moves no level, no date, no class and no exam: not today, and not on the days after it."""
        self.PROGRESS, looks = True, []
        for again in (False, True):
            self.setUp()
            for cid in self.study.state()["done"] if again else ():
                for n in range(1, sum(len(ch["topics"]) for ch in self.study.c.classes[cid]["chapters"]) + 1):
                    self.turn(cid, n, (2, 24, 200)[n % 3])
            for day in (1, 3, 11):
                self.to(day, 23)
                x = self.study.state()
                looks.append({"now": x["now"], "done": x["done"], "exams": x["exams"], "gym": x["dash"]["gym"], "review": x["dash"]["review"],
                              "kts": {k: (y["status"], y["days"], y["next"]) for k, y in x["kts"].items()}})
        self.assertEqual(looks[:3], looks[3:])


class TimeZones(RealDays):
    def test_the_same_moments(self):
        """One history, written in two time zones."""
        row = lambda at, q, right: dict(at=at, type="answer", place="review", question=q, right=right, picked=None if right else "self", seconds=30, expected=30)
        one = [row("2027-01-04T12:00:00+00:00", "x-m1", True), row("2027-01-04T10:00:00-03:00", "x-m2", False)]
        two = [one[0], row("2027-01-04T13:00:00+00:00", "x-m2", False)]
        for some in (one, two, one[::-1]):
            x = engine.replay(some)["x"]
            self.assertEqual(engine.difficulty(some, {})["x"].level, "easy")
            self.assertEqual(x.deadline, datetime(2027, 1, 5, 13, tzinfo=timezone.utc))
        void = {"x-m2": "2027-01-04T13:00:00+00:00"}
        self.assertEqual(engine.replay(one, void)["x"].wrong_days, 0)
        self.assertEqual(engine.difficulty(one, void)["x"].level, "medium")
        void = {"x-m2": "2027-01-04T12:30:00+00:00"}                        # the question was corrected before this answer. As text the answer looks older
        self.assertEqual(engine.replay(one, void)["x"].wrong_days, 1)

    def test_a_flight_to_the_west(self):
        """The day of study never goes back."""
        row = lambda at, q: dict(at=at, type="answer", place="review", question=q, right=True, seconds=30, expected=30)
        some = [row("2027-01-05T05:00:00+09:00", "x-m1"), row("2027-01-04T18:00:00-08:00", "x-h1"), row("2027-01-05T12:00:00-08:00", "x-m2")]
        x = engine.replay(some)["x"]
        self.assertEqual((x.right_days, x.wrong_days), (1, 0))
        self.assertGreater(x.half_life, 0)

    def test_the_line_after_the_last_one(self):
        self.read("M01-C01", pages=[1])
        last = self.study.c.history[-1]["at"]
        self.at -= timedelta(minutes=30)                                    # the clock of the computer was corrected
        self.turn("M01-C01", 2)
        self.assertEqual(self.study.c.history[-1]["at"], last)
        self.at = (self.at + timedelta(hours=1)).astimezone(timezone(timedelta(hours=-5)))
        self.turn("M01-C01", 3)
        self.assertEqual(engine.moment(self.study.c.history[-1]["at"]), self.at.replace(microsecond=0).timestamp(), "another time zone is no clock that goes back")

    def test_a_sign_from_another_question(self):
        """The wrong option belongs to another idea: its review comes nearer, as in a course without time zones."""
        def row(day, q, right, picked=None):
            return dict(at=f"2027-01-{day:02}T10:00:00-03:00", type="answer", place="review", question=q, right=right, **({} if right else {"picked": picked}), seconds=30, expected=30)
        base = [row(d, q, True) for d, q in ((4, "b-m1"), (5, "b-h1"), (7, "b-m2"), (7, "b-h2"), (7, "b-m3"), (12, "b-h3"))]
        naive = lambda some: [{**e, "at": e["at"][:19]} for e in some]
        wrong, right = [row(13, "a-m1", False, "b")], [{**row(13, "a-h1", True), "kts": ["a", "b"]}]
        found = []
        for as_ in (lambda some: some, naive):
            before, bad, good = (engine.next_days(engine.replay(as_(base + more)))["b"] for more in ([], wrong, right))
            self.assertLess(bad, before)
            self.assertGreater(good, before)
            found.append((before, bad, good))
        self.assertEqual(*found)


class Files(RealDays):
    def path(self, name):
        return self.folder / "progress" / name

    def test_the_days_before(self):
        """activity.json has only today, so every message writes a small file. All sums stay the same."""
        self.read("M01-C01")
        self.answer("percentage-e2", place="class")
        self.assertFalse(self.path("activity.jsonl").exists())
        first = self.study.state()["lessonTimes"]
        self.to(2, 19)
        self.look("M01-C02", 1, 10)
        self.assertEqual(list(json.loads(self.text("activity.json"))), ["session-20270105"])
        self.assertEqual([json.loads(x)["session"] for x in self.text("activity.jsonl").splitlines()], ["session-20270104"])
        now = self.study.state()
        self.assertEqual({k: x for k, x in now["lessonTimes"].items() if k == "M01-C01"}, first)
        self.assertEqual(now["lessonTimes"]["M01-C02"]["active"], 10)
        self.assertIn("M01-C01", now["done"])
        self.open()
        self.assertEqual(self.study.state()["lessonTimes"], now["lessonTimes"], "and after a new start")

    def test_a_page_that_was_open_at_night(self):
        v = self.look("M01-C01", 1, 20, "pause")
        self.to(2, 9)
        self.look("M01-C01", 2, 5)
        self.at += timedelta(seconds=60)
        self.study.activity({**v, "active": 50, "elapsed": 9000, "seq": 9, "state": "finish"})
        self.to(3, 9)
        self.look("M01-C01", 2, 5)
        self.assertEqual(self.study.state()["lessonTimes"]["M01-C01"]["active"], 60, "50 seconds of this visit, not 20 and 50")

    def test_damaged(self):
        self.read("M01-C01")
        for text in ("{", "[]", "", "null", '{"session-1": 5}', '{"session-1": {"visits": {"a": 1, "b": {"kind": "reading"}}}}'):
            self.path("activity.json").write_text(text, "utf-8")
            self.open()
            self.assertIn("M01-C01", self.study.state()["done"], text)
            self.look("M01-C02", 1, 10)
            self.assertEqual(self.study.state()["lessonTimes"]["M01-C02"]["active"], 10)
            self.path("activity.json").unlink()
        self.assertEqual(self.text("activity-damaged.json"), "null", "the last file that nobody could read is kept")
        good = self.text("history.jsonl").splitlines()
        for key, value in (("active", "x"), ("active", None), ("focus", []), ("level", ["easy"]), ("kts", 5), ("recordedAt", "yesterday"), ("class", 7)):
            self.path("history.jsonl").write_text("\n".join([json.dumps(json.loads(good[0]) | {key: value}), *good[1:]]) + "\n", "utf-8")
            self.open()
            self.assertTrue(self.study.state()["dash"], (key, value))
            self.assertEqual([p.line for p in Course(self.folder).problems], [1], (key, value))

    def test_a_visit_with_a_wrong_value(self):
        v = self.look("M01-C01", 1, 20)
        old = json.loads(self.text("activity.json"))
        for key in ("at", "startedAt", "kind", "state", "seq", "active", "elapsed", "focus", "attemptId"):
            for value in (None, [], "x", -1, {"a": 1}, "0001-01-01T00:00:00", 10 ** 30):
                old["session-20270104"]["visits"][v["attemptId"]] = {**v, "at": self.at.isoformat(), key: value}
                for name, text in (("activity.json", json.dumps(old)), ("activity.jsonl", json.dumps({"session": "session-20270104", **old["session-20270104"]}) + "\n{\n")):
                    self.path(name).write_text(text, "utf-8")
                    self.open()
                    self.assertTrue(self.study.state()["dash"], (name, key, value))
                    self.path(name).unlink()

    def test_growth(self):
        """In one pass: the same numbers as day by day."""
        self.PROGRESS = True
        super().setUp()
        s, days = self.study, {engine.study_day(e["at"]) for e in self.study.c.history}
        void = study.void_answers(s.c.marks)
        slow = {d: sum(k in s.kts and x.mastered is not None for k, x in engine.replay(s.c.history, void, until=d).items()) for d in days}
        got = {engine.study_day(g["day"] + "T12:00:00"): g["n"] for g in s.growth(days)}
        self.assertEqual({d: got[d] for d in days}, slow)
        self.assertGreater(max(slow.values()), 2)


if __name__ == "__main__":
    unittest.main()
