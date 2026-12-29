"""The gym: who trains, what an answer there counts, and the curve of forgetting."""
import json
import random
import unittest
from datetime import timedelta

from study_help import WithCourse, given
from test_real_days import RealDays
from parts import blocks, engine, exam, gym, study
from parts.files import Course


class InTheGym(RealDays):
    def look_in(self, k=None):
        return gym.show(self.study, {"kt": k} if k else {})

    def who(self):
        return [(x["kt"], x["why"], x["step"]) for x in self.look_in()["list"]]

    def train(self, k, *right):
        """Answers the questions of the gym, one after the other."""
        out = []
        for ok in right:
            q = self.look_in(k)["question"]
            out.append((q["id"], self.answer(q["id"], ok, place="gym")))
        return out

    def ready(self, *classes, day=1):
        """These classes were read, and all concepts were right once in the review of the next day."""
        for cid in classes:
            self.read(cid)
        self.to(day + 1, 9)
        self.review()


class WhoTrains(InTheGym):
    def test_nobody_yet(self):
        o = self.look_in()
        self.assertEqual((o["list"], o["rest"], o["done"], o["curves"], o["sure"]), ([], 0, [], {}, None))
        self.assertEqual(self.study.state()["dash"]["gym"], {"n": 0, "rest": 0, "done": 0, "why": {}, "kts": []})
        self.read("M01-C01")
        o = self.look_in()
        self.assertEqual((o["list"], o["sure"]), ([], None), "read today: the first question comes tomorrow")

    def test_an_error(self):
        self.ready("M01-C01")
        self.to(6, 19)
        q = self.list()[0]
        k = q.rsplit("-", 1)[0]
        self.answer(q, False)
        self.assertEqual(self.who()[0], (k, "wrong", "train"))
        x = self.look_in()["list"][0]
        self.assertEqual((x["place"], x["n"], x["day"], x["level"][0]), ("review", 2, "2027-01-09", q.rsplit("-", 1)[1][0]))
        self.train(k, True)
        self.assertEqual(self.look_in(k)["n"], 1, "one more")
        self.train(k, True)
        self.assertNotIn(k, [x[0] for x in self.who()])
        self.assertEqual([x["kt"] for x in self.look_in()["done"]], [k])
        self.assertEqual(self.look_in(k)["step"], "done")
        self.to(7, 19)
        self.assertIn(k, [q.rsplit("-", 1)[0] for q in self.list()], "the review of the next day asks without help")
        self.assertNotIn(k, [x[0] for x in self.who()], "and it was trained")

    def test_the_second_try(self):
        """In a class: wrong, then right at once, was no error. Two times wrong was one."""
        self.read("M01-C01")
        self.answer("percentage-e1", False, place="class")
        self.answer("percentage-e1", True, place="again")
        self.assertEqual(self.who(), [])
        self.answer("interest-e1", False, place="class")
        self.answer("interest-e1", False, place="again")
        self.assertEqual(self.who(), [("interest", "wrong", "train")])

    def test_forgotten(self):
        for cid in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(cid)
        self.to(3, 9)
        self.assertEqual(self.who(), [], "one day late is not late")
        self.to(8, 9)
        o = self.look_in()
        self.assertEqual({x["why"] for x in o["list"]}, {"old"})
        self.assertEqual((len(o["list"]), o["rest"]), (gym.MOST, len(self.study.read_kts()) - gym.MOST))
        now = [x["now"] for x in o["list"]]
        self.assertEqual(now, sorted(now))
        k = o["list"][0]["kt"]
        first = [q["id"] for q in self.study.review() if q["id"].startswith(k + "-")]
        self.assertEqual(self.look_in(k)["question"]["id"], first[0], "the same question as in the review")
        self.assertEqual(self.look_in(k)["n"], len(first))
        r = self.train(k, *[True] * len(first))
        self.assertEqual({(x["place"], x["assisted"]) for _, x in r}, {("review", False)})
        self.assertFalse([q for q in self.study.review() if q["id"].startswith(k + "-")], "answered once is answered")
        self.assertEqual(self.look_in(k)["step"], "done")
        self.to(9, 9)
        self.assertEqual(self.study.replay()[k].right_days, 1)

    def test_behind_the_goal(self):
        """The review takes 15 questions. The gym also has what did not fit, and the answer still counts."""
        self.study.change(goal=15)
        for cid in ("M01-C01", "M01-C02", "M01-C03", "M02-C01"):
            self.read(cid)
        self.to(8, 9)
        self.review()
        self.assertGreater(self.study.deferred, 0)
        k = self.look_in()["list"][0]["kt"]
        self.assertEqual(self.train(k, True)[0][1]["place"], "review")

    def test_five_a_day(self):
        self.ready("M01-C01", "M01-C02", "M01-C03")
        self.to(12, 9)
        while some := self.list():
            self.answer(some[0], False)
        o = self.look_in()
        self.assertEqual((len(o["list"]), len(set(self.study.read_kts())) - gym.MOST), (gym.MOST, o["rest"]))
        for n in range(gym.MOST):
            k = self.who()[0][0]
            self.train(k, True, True)
            now = self.look_in()
            self.assertEqual((len(now["list"]), len(now["done"]), now["rest"]), (gym.MOST - 1 - n, n + 1, o["rest"]))
        self.assertEqual(self.study.state()["dash"]["gym"], {"n": 0, "rest": o["rest"], "done": 5, "why": {}, "kts": []})
        other = next(k for k in self.study.read_kts() if k not in {x["kt"] for x in now["done"]})
        self.assertEqual(self.look_in(other)["step"], "train", "who wants more can go on")

    def test_the_base(self):
        """Wrong on 2 days, and the concept that it needs is weak: this one comes first."""
        self.ready("M01-C01", "M01-C02", "M01-C03")
        k, base = next((k, n) for k, x in self.study.kts.items() for n in x["needs"] if k in self.study.read_kts() and n in self.study.read_kts())
        for day in range(3, 40):
            self.to(day, 9)
            some = [q for q in self.list() if q.rsplit("-", 1)[0] in (k, base)]
            for q in some:
                if q in self.list():
                    self.answer(q, False)
            if self.study.replay()[k].wrong_days >= 2 and base in {x[0] for x in self.who()}:
                break
        names = [x[0] for x in self.who()]
        self.assertLess(names.index(base), names.index(k))
        x = self.look_in()["list"][names.index(base)]
        self.assertEqual(x["for"], k)

    def test_a_page_in_a_hurry(self):
        self.turn("M01-C01", 1, 2)
        self.assertEqual(self.who(), [("percentage", "check", "check")])
        (_, r), = self.train("percentage", True)
        self.assertEqual((r["place"], r["assisted"]), ("class", False))
        self.assertEqual(self.look_in()["list"], [])
        self.assertEqual([x["kt"] for x in self.look_in()["done"]], ["percentage"])
        self.assertEqual(self.study.replay()["percentage"].right_days, 0, "one quick question is no day")

    def test_a_look_back(self):
        """This concept was right without help. A short or a long look at its page is no reason for a question, until it goes wrong."""
        self.ready("M01-C01")
        for seconds in (2, 200):
            self.turn("M01-C01", 1, seconds)
            self.assertEqual(self.who(), [])
        self.to(6, 19)
        self.answer(next(q for q in self.list() if q.startswith("percentage-")), False)
        self.assertEqual(self.who()[0], ("percentage", "wrong", "train"))
        self.turn("M01-C01", 1, 2)
        self.train("percentage", True, True)
        self.assertNotIn("percentage", [x[0] for x in self.who()])

    def test_a_check_that_goes_wrong(self):
        self.turn("M01-C01", 1, 2)
        self.train("percentage", False)
        self.assertEqual(self.who(), [("percentage", "wrong", "train")])

    def test_a_concept_that_is_well(self):
        """The student can take any concept that was read: one question without help first."""
        self.ready("M01-C01")
        x = self.look_in("percentage")
        self.assertEqual((x["why"], x["step"]), (None, "check"))
        self.train("percentage", True)
        self.assertEqual(self.look_in("percentage")["step"], "done")
        for k in ("no-such-kt", 5, ["percentage"], next(k for k, x in self.study.kts.items() if x["home"] == "M03-C01")):
            with self.assertRaises(study.Wrong):
                gym.show(self.study, {"kt": k})

    def test_a_question_that_was_wrong(self):
        """Claude corrected the question: the error is no error any more."""
        self.ready("M01-C01")
        self.to(6, 19)
        q = self.list()[0]
        self.answer(q, False)
        wrong = lambda: [x[0] for x in self.who() if x[1] == "wrong"]
        self.assertEqual(wrong(), [q.rsplit("-", 1)[0]])
        self.at += timedelta(minutes=1)
        with open(self.folder / "progress/marks.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": self.at.isoformat(), "id": q, "solved": "new", "void": True}) + "\n")
        self.assertEqual(wrong(), [])


class Training(InTheGym):
    def wrong(self, level="medium"):
        """A concept that went wrong in a review with a question of this level."""
        self.ready("M01-C01")
        self.to(6, 19)
        k = "percentage"
        q = next(x for x in self.study.c.questions if x.startswith(f"{k}-{level[0]}") and x not in self.study.last_asked())
        self.answer(q, False)
        return k, q

    def test_it_never_counts(self):
        """No level, no date, no day and no proficiency moves. Only the review of the next day shows what stayed."""
        k, _ = self.wrong()
        look = lambda: (lambda x, d: (x.score, x.known, x.half_life, x.right_days, x.deadline, x.person.shift, d.level, d.errors))(self.study.replay()[k], self.study.facts().levels[k])
        before, now = look(), self.study.state()["kts"][k]["recall"]
        r = self.train(k, True, True)
        self.assertEqual({(x["place"], x["assisted"], tuple(x["mastered"])) for _, x in r}, {("class", True, ())})
        self.assertEqual(look(), before)
        self.assertAlmostEqual(self.study.state()["kts"][k]["recall"], now, delta=.011)
        lines = [json.loads(x) for x in self.text("history.jsonl").splitlines()][-2:]
        self.assertTrue(all(x["gym"] is True and x["assisted"] is True for x in lines))

    def test_the_ladder(self):
        """One level up after a right answer, one down after an error, and never over the level that went wrong."""
        for wrong, right, levels in (("medium", (True, True), "em"), ("hard", (True, True), "mh"), ("easy", (True, True), "em"), ("medium", (False, True, True), "eem"), ("hard", (False, True, True), "mem")):
            with self.subTest(wrong=wrong, right=right):
                self.setUp()
                k, _ = self.wrong(wrong)
                self.assertEqual("".join(q.rsplit("-", 1)[1][0] for q, _ in self.train(k, *right)), levels)

    def test_four_tries(self):
        k, _ = self.wrong()
        self.train(k, False, False, False, False)
        x = self.look_in(k)
        self.assertEqual((x["step"], x["question"], x["result"]["later"], x["result"]["practice"]), ("later", None, True, [False] * 4))
        self.assertEqual((k in [x[0] for x in self.who()], len(self.look_in()["done"])), (False, 1))
        self.to(7, 9)
        self.assertEqual(self.look_in(k)["step"], "test", "tomorrow it goes on")

    def test_no_question_twice(self):
        """Not two times on one day, never one of an exam, and the best one for tomorrow stays."""
        k, first = self.wrong()
        used = [first]
        best = self.study.pick(k, "medium", self.study.read_kts(), self.study.asked())["id"]
        for ok in (False, False, True):
            q = self.look_in(k)["question"]["id"]
            self.assertNotIn(q, used)
            self.assertNotEqual(q, best)
            self.assertFalse(self.study.c.questions[q]["exam"])
            used.append(q)
            self.answer(q, ok, place="gym")
        self.to(7, 9)
        self.assertIn(best, self.list())

    def test_the_error(self):
        """The question, both answers and the reason: only after the answer, and never while the same concept is asked without help."""
        self.ready("M01-C01")
        self.to(6, 19)
        x = self.look_in("percentage")
        self.assertEqual((x["step"], x["error"]), ("test", None))
        q = self.study.c.questions[x["question"]["id"]]
        self.assertNotIn("right", x["question"])
        self.assertNotIn(q["why"], json.dumps(x, ensure_ascii=False))
        self.answer(q["id"], False, place="gym")
        e = self.look_in("percentage")["error"]
        self.assertEqual((e["q"], e["yours"], e["right"], e["why"], e["place"]), (q["q"], study.told(q, given(q, False)), study.solution(q), q["why"], "review"))
        self.to(7, 9)
        x = self.look_in("percentage")
        self.assertEqual((x["why"], x["step"], x["error"]), ("wrong", "test", None))

    def test_a_question_of_an_open_exam(self):
        """It went wrong in a class, and an exam that is open asks it, too: no solution before this part is handed in."""
        for cid in ("M01-C01", "M01-C02", "M01-C03", "M01-C04", "M01-C05", "M01-C06", "M02-C01", "M02-C02", "M02-C03", "M02-C04"):
            if cid in self.study.c.classes:
                self.read(cid)
        p = exam.start(self.study, "M02")
        q = p["questions"][0]["id"]
        k, why = q.rsplit("-", 1)[0], self.study.c.questions[q]["why"]
        self.answer(q, False, place="class")
        x = self.look_in(k)
        self.assertEqual((x["step"], set(x["error"])), ("train", {"day", "place"}))
        self.assertNotIn(why, json.dumps(x, ensure_ascii=False))
        exam.send(self.study, {"exam": p["exam"], "part": p["part"], "answers": {}})
        self.assertEqual(self.look_in(k)["error"]["why"], why)

    def test_closed_in_the_middle(self):
        """The window of the server was closed after every answer: nothing is lost, and nothing is asked again."""
        k, _ = self.wrong()
        seen = set()
        for ok in (True, False, True):
            self.open()
            x = self.look_in(k)
            self.assertNotIn(x["question"]["id"], seen)
            seen.add(x["question"]["id"])
            self.answer(x["question"]["id"], ok, place="gym")
        self.open()
        self.assertEqual(self.look_in(k)["step"], "done")

    def test_the_day_turns(self):
        """The material was open at 3:55, the answer comes at 4:05. The concept is due now, but after the material an answer proves nothing."""
        k, _ = self.wrong()
        self.to(7, 3, 55)
        q = self.look_in(k)["question"]["id"]
        self.to(7, 4, 5)
        self.assertEqual(self.look_in(k)["step"], "test")
        r = self.answer(q, True, place="gym", assisted=True)
        self.assertTrue(r["assisted"])
        self.assertEqual(self.look_in(k)["step"], "test", "the review of today is still open")

    def test_two_windows(self):
        k, _ = self.wrong()
        q = self.look_in(k)["question"]["id"]
        self.answer(q, True, place="gym")
        r = self.answer(q, True, place="gym")
        self.assertEqual(r["place"], "again")
        self.assertEqual(self.look_in(k)["right"], 1, "the same answer again is no second one")

    def test_with_the_page_open(self):
        """The student opened the explanation during the first question: it is no answer without help."""
        self.ready("M01-C01")
        self.to(6, 19)
        q = self.look_in("percentage")["question"]["id"]
        self.answer(q, True, place="gym", assisted=True)
        self.assertEqual(self.look_in("percentage")["step"], "test")
        self.assertEqual(self.study.replay()["percentage"].today, [])

    def test_the_time(self):
        """The minutes in the gym are study time, but no time of the class."""
        self.ready("M01-C01")
        before = self.study.state()
        self.study.activity({**self.visit(120), "place": "gym", "kt": "percentage", "kind": "reading", "state": "finish", "seq": 2})
        after = self.study.state()
        self.assertEqual(after["lessonTimes"], before["lessonTimes"])
        self.assertEqual(after["dash"]["weeks"][0]["minutes"], before["dash"]["weeks"][0]["minutes"] + 2)
        self.study.activity({**self.visit(120), "place": "gym", "kt": "no-such-kt", "kind": "reading", "state": "finish", "seq": 2})
        self.assertEqual(self.study.state()["dash"]["weeks"], after["dash"]["weeks"])

    def test_the_way_on(self):
        """All classes are read and nothing is due: a focus block leads to the gym."""
        self.ready(*[x["id"] for x in self.study.c.classes_in_order()])
        self.to(3, 9)
        self.review()
        while self.list():
            self.review()
        k = next(iter(self.study.kts))
        self.assertIsNone(self.study.state()["dash"]["block"]["to"])
        self.answer(next(q for q in self.study.c.questions if q.startswith(k + "-e") and q not in self.study.asked()), False, place="class")
        self.assertEqual(self.study.state()["dash"]["block"]["to"], "gym")

    def test_a_block_goes_on_here(self):
        """The window was closed in the gym. The review of today is open, too, but the block goes on where it stopped."""
        k, _ = self.wrong()
        self.assertTrue(self.list())
        b = blocks.change(self.study, {"do": "start", "seconds": 300})["open"]["id"]
        say = lambda n, **place: blocks.change(self.study, {"do": "stop", "id": b, "tab": "x", "seq": n, "active": 0, "why": "leave", "place": place})
        to = lambda: self.study.state()["dash"]["block"]["open"]["to"]
        say(1, review=True)
        self.assertEqual(to(), "review")
        say(2, gym=True)
        self.assertEqual(to(), "gym")
        self.train(k, True, True)
        while x := self.look_in()["list"]:
            self.train(x[0]["kt"], True)
        self.assertEqual(to(), "M01-C02", "nobody trains any more, and the review is done, too")


class TheCurve(InTheGym):
    def test_the_same_number_everywhere(self):
        self.ready("M01-C01", "M01-C02")
        self.to(9, 19)
        o = self.look_in()
        k = o["list"][0]["kt"]
        now, x = self.study.state()["kts"], self.look_in(k)
        for y in o["list"]:
            if now[y["kt"]]["status"] != "new":
                self.assertAlmostEqual(y["now"], now[y["kt"]]["recall"], 2)
            c = o["curves"][y["kt"]]
            self.assertAlmostEqual(c["past"][-1][1], y["now"], delta=.006)
            self.assertAlmostEqual(c["next"][0][1], y["now"], delta=.006)
            self.assertEqual((y["step"], c["review"][0], now[y["kt"]]["next"]), ("test", 0, self.at.date().isoformat()), "its review is today")
        n = x["n"]
        self.train(k, *[True] * n)
        r = self.look_in(k)["result"]
        self.assertAlmostEqual(r["before"], x["now"], 2)
        self.assertAlmostEqual(r["now"], self.study.state()["kts"][k]["recall"], 2)
        self.assertGreater(r["now"], r["before"])
        self.assertEqual((r["free"], r["practice"]), ([True] * n, []))
        self.assertEqual(r["next"], self.study.state()["kts"][k]["next"])

    def test_the_time_of_the_day(self):
        """0 days from now is this moment. The page needs to know how much of the day of study is over, or it writes the wrong date under the curve."""
        self.ready("M01-C01")
        for day, hour, part in ((5, 4, 0), (5, 16, .5), (5, 22, .75), (6, 1, .875), (6, 4, 0)):
            with self.subTest(day=day, hour=hour):
                self.to(day, hour)
                self.assertEqual(self.look_in("percentage")["curve"]["part"], part)

    def test_how_it_looks(self):
        """It jumps with an answer, falls until the next one, and after a right answer it falls slower."""
        self.ready("M01-C01")
        for day in (4, 7, 13):
            self.to(day, 9)
            self.review()
        self.to(20, 9)
        c = self.look_in()["curves"].get("percentage") or gym.show(self.study, {"curve": "percentage"})["curve"]
        past, marks = c["past"], c["marks"]
        self.assertEqual(past, sorted(past, key=lambda p: p[0]))
        self.assertTrue(all(-60 <= t <= 0 and 0 < p < 1 for t, p in past))
        self.assertTrue(all(b[1] < a[1] for a, b in zip(c["next"], c["next"][1:])))
        jumps = [(a, b) for a, b in zip(past, past[1:]) if b[1] > a[1]]
        self.assertEqual(len(jumps), len(marks) - 1)
        self.assertTrue(all(a[0] == b[0] for a, b in jumps), "straight up")
        self.assertEqual([m[2:] for m in marks][0], [0, 0], "the page")
        self.assertTrue(all(r and not w for _, _, r, w in marks[1:]))
        half = [x.half_life for x in [engine.replay(self.study.c.history, until=d)["percentage"] for d in sorted({engine.study_day(e["at"]) for e in self.study.c.history})]]
        self.assertEqual(half, sorted(half))
        self.assertGreater(half[-1], half[0])

    def test_with_and_without(self):
        """After an answer without help the page shows where the curve would be without it."""
        self.ready("M01-C01")
        self.to(9, 9)
        k = self.look_in()["list"][0]["kt"]
        n = self.look_in(k)["n"]
        self.assertNotIn("without", self.look_in(k)["curve"])
        self.train(k, *[True] * n)
        x = self.look_in(k)
        c = x["curve"]
        self.assertEqual([t for t, _ in c["without"]], [t for t, _ in c["next"]])
        self.assertTrue(all(a[1] < b[1] for a, b in zip(c["without"], c["next"])))
        self.assertAlmostEqual(c["without"][0][1], x["result"]["before"], delta=.006)
        self.assertEqual(c["review"][0], (study.date.fromisoformat(x["result"]["next"]).toordinal() - self.study.today))

    def test_what_tomorrow_can_bring(self):
        """The number that the page promises for a right answer tomorrow is the one that the engine gives then."""
        self.ready("M01-C01")
        self.to(6, 19)
        q = next(x for x in self.list() if "-m" in x)
        k = q.rsplit("-", 1)[0]
        self.answer(q, False)
        self.train(k, True, True)
        r = self.look_in(k)["result"]
        self.assertEqual((r["before"], r["free"], r["next"]), (None, [], "2027-01-10"))
        self.to(7, 19, 5)
        q = next(x for x in self.study.c.questions if x.startswith(k + "-m") and x not in self.study.last_asked())
        self.answer(q, True)
        self.assertAlmostEqual(self.study.state()["kts"][k]["recall"], r["hope"], delta=.03)

    def test_an_old_course(self):
        """Lines from before: no time zone, no `given`, no sessions. The gym opens at once."""
        self.PROGRESS = True
        for name in ("money-basics", "el-corazon", "independencia-do-brasil"):
            with self.subTest(name):
                self.NAME = name
                WithCourse.setUp(self)
                some = [json.loads(x) for x in self.text("history.jsonl").splitlines()]
                last = max(x["at"] for x in some)[:19]
                self.assertFalse(any(x.get("recordedAt") for x in some))
                for days in (0, 1, 9, 400):
                    self.clock.at = study.datetime.fromisoformat(last) + timedelta(days=days)
                    o = self.look_in()
                    self.assertLessEqual(len(o["list"]), gym.MOST)
                    self.assertEqual(o["sure"]["of"], len({x["question"].rsplit("-", 1)[0] for x in some if x["type"] == "answer"}))
                    for y in o["list"]:
                        x = self.look_in(y["kt"])
                        self.assertAlmostEqual(x["curve"]["past"][-1][1], x["now"], delta=.006)
                        self.assertTrue(x["question"])
                        if x["error"] and "q" in x["error"]:
                            self.assertTrue(x["error"]["right"] and x["error"]["why"])
                self.assertGreater(len(o["list"]) + o["rest"], 10)

    def test_the_check(self):
        """The pages say how many right answers were expected. It is the sum of what the engine said before every answer."""
        self.ready("M01-C01")
        self.assertGreater(len(next(iter(self.study.replay().values())).person.tests), 3)
        self.assertIsNone(self.look_in()["fit"], "a few answers say nothing")
        self.ready("M01-C02", "M01-C03", day=2)
        for day in range(4, 12):
            self.to(day, 9)
            self.review()
        person = next(iter(self.study.replay().values())).person
        fit = self.look_in()["fit"]
        self.assertEqual((fit["of"], fit["right"]), (min(60, len(person.tests)), sum(ok for _, ok in person.tests[-60:])))
        self.assertEqual(fit["expected"], round(sum(p for p, _ in person.tests[-60:])))


class AnyStory(InTheGym):
    """A student who does anything on any day, and what must be true at every moment. Two halves, because every class of a file runs side by side."""

    def look_everywhere(self):
        s, state, o = self.study, self.study.state(), self.look_in()
        short = state["dash"]["gym"]
        self.assertEqual((short["n"], short["rest"], short["done"]), (len(o["list"]), o["rest"], len(o["done"])))
        self.assertLessEqual(len(o["list"]) + len(o["done"]), max(gym.MOST, len(o["done"])))
        self.assertEqual(sum(short["why"].values()), short["n"])
        asked, waits, open_ = s.asked(), exam.waiting(s), {q["kts"][0] for q in s.review()}
        for x in [*o["list"], *o["done"]]:
            y = self.look_in(x["kt"])
            self.assertEqual(y["step"] in gym.NEXT, bool(y["question"]))
            self.assertEqual(y["result"] is None, bool(y["question"]))
            c = y["curve"]
            self.assertTrue(all(0 < p < 1 for _, p in [*c["past"], *c["next"]]))
            if y["question"]:
                q = s.c.questions[y["question"]["id"]]
                self.assertFalse(q["exam"] or q["id"] in asked)
                if y["step"] != "test":
                    self.assertNotIn(q["id"], waits)
                    self.assertNotIn(x["kt"], open_, "what the review still asks is a test")
        return o

    def month(self, *seeds):
        found = set()
        for seed in seeds:
            with self.subTest(seed=seed):
                self.setUp()
                dice, day, classes, kinds = random.Random(seed), 1, [x["id"] for x in self.study.c.classes_in_order()], set()
                for _ in range(16):
                    self.to(day, dice.choice((9, 19, 23)), dice.randrange(60))
                    for _ in range(dice.randint(1, 3)):
                        what = dice.choice(("class", "review", "gym", "gym"))
                        if what == "class" and classes:
                            cid = classes.pop(0)
                            self.read(cid, dice.choice((1, 24, 24, 24)))
                            for q in [q for ch in self.study.c.classes[cid]["chapters"] for t in ch["topics"] for q in t.get("exercise", ())][:3]:
                                if not self.answer(q, dice.random() < .7, place="class")["right"]:
                                    self.answer(q, dice.random() < .6, place="again")
                        elif what == "review":
                            for _ in range(dice.randint(1, 12)):
                                if some := self.list():
                                    self.answer(some[0], dice.random() < .65)
                        else:
                            some, all_ = [x["kt"] for x in self.look_in()["list"]], sorted(self.study.read_kts() & set(self.study.kts))
                            some = some if some and dice.random() < .7 else dice.sample(all_, len(all_))
                            for _ in range(dice.randint(1, 8) if some else 0):
                                x = self.look_in(some[0])
                                if not x["question"]:
                                    break
                                kinds.add((x["why"], x["step"]))
                                before = self.study.replay()[some[0]].score
                                r = self.answer(x["question"]["id"], dice.random() < .7, place="gym", assisted=dice.random() < .1)
                                self.assertEqual(r["place"], "review" if x["step"] == "test" else "class")
                                if x["step"] == "train":
                                    self.assertEqual(self.study.replay()[some[0]].score, before)
                    self.look_everywhere()
                    day += dice.choice((1, 1, 1, 2, 4))
                self.assertEqual(Course(self.folder).problems, [], "every line is a good one")
                found |= kinds
        self.assertGreaterEqual(found, {("wrong", "test"), ("wrong", "train"), ("old", "test"), (None, "test"), (None, "check")}, "the stories have everything in them")


class StoryA(AnyStory):
    def test_two_months(self):
        self.month(0, 3)


class StoryB(AnyStory):
    def test_two_months(self):
        self.month(1, 6)


if __name__ == "__main__":
    unittest.main()
