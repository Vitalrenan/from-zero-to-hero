"""Focus blocks with a clock that the test sets: what counts, what is a pause, and what is still there after the window was closed."""
import json
import unittest
from datetime import datetime, timedelta

from study_help import FIRST, WithCourse, given
from parts import blocks, exam                                              # noqa: E402
from parts.files import Course                                              # noqa: E402
from parts.study import Study, Wrong                                        # noqa: E402


class WithBlocks(WithCourse):
    def setUp(self):
        super().setUp()
        self.at, self.tab, self.seq, self.active, self.id = FIRST, "page-1", 0, 0, None
        self.study.clock = self.tick = lambda: self.at

    def wait(self, seconds):
        self.at += timedelta(seconds=seconds)

    def again(self):
        """The study server was closed, too. A page that opens again starts with what was saved."""
        self.study = Study(self.folder, self.tick)
        self.tab, self.seq = f"{self.tab}+", 0
        self.active = (self.view()["open"] or {"active": 0})["active"]

    def begin(self, seconds):
        self.id = blocks.change(self.study, {"do": "start", "seconds": seconds})["open"]["id"]
        self.active = 0
        return self.say("go")

    def say(self, do, **more):
        self.seq += 1
        return blocks.change(self.study, {"do": do, "id": self.id, "tab": self.tab, "seq": self.seq, "active": self.active, **more})["open"]

    def focus(self, seconds):
        """Like the page: it writes every 15 seconds."""
        while seconds > 0:
            step = min(15, seconds)
            self.wait(step)
            self.active, seconds = self.active + step, seconds - step
            self.say("go")

    def view(self):
        return self.study.state()["dash"]["block"]

    def lines(self):
        return [json.loads(x) for x in self.text("blocks.jsonl").splitlines()]


class Blocks(WithBlocks):
    def test_300_420_and_720_active_seconds(self):
        for n, (seconds, rest, extra) in enumerate(((300, 60, 0), (420, 120, 48), (720, 180, 0))):
            self.begin(seconds)
            self.focus(seconds - 40)
            self.wait(900)                                                  # a long pause, and it does not make the block longer
            self.focus(40 + extra)
            self.assertEqual(self.view()["open"]["active"], seconds + extra)
            self.assertIsNone(self.say("end"))
            x = self.lines()[n]
            self.assertEqual((x["planned"], x["active"], x["extra"], x["how"]), (seconds, seconds, extra, "done"))
            self.assertEqual(blocks.change(self.study, {"do": "last"})["rest"], rest)

    def test_two_blocks_of_7_leave_6_minutes(self):
        self.study.change(goal=30)                                          # 30 questions = 20 minutes a day
        before = self.text("settings.json")
        self.assertEqual({k: self.view()[k] for k in ("goal", "today", "left", "last", "suggest")}, {"goal": 20, "today": 0, "left": 20, "last": None, "suggest": None})
        for today, left, suggest in ((7, 13, 420), (14, 6, 300)):
            self.begin(420)
            self.focus(420)
            self.say("end")
            self.wait(120)                                                  # the break is no study
            v = self.view()
            self.assertEqual((v["today"], v["left"], v["last"], v["suggest"], v["goal"]), (today, left, 420, suggest, 20))
        self.begin(300)
        self.focus(300)
        self.say("end")
        self.assertEqual({k: self.view()[k] for k in ("today", "left", "suggest")}, {"today": 19, "left": 1, "suggest": 300})
        self.assertEqual(self.text("settings.json"), before, "a block never changes the goal")

    def test_exactly_the_rest(self):
        self.study.change(goal=30)
        for seconds, active in ((300, 60), (720, 720)):
            self.begin(seconds)
            self.focus(active)
            self.say("end")
        self.assertEqual({k: self.view()[k] for k in ("today", "left", "last", "suggest")}, {"today": 13, "left": 7, "last": 720, "suggest": 420})

    def test_nothing_is_left_out(self):
        """What does not fit waits, and so does everything after it."""
        self.assertEqual(blocks.fits([("questions", 100), ("questions", 250), ("pages", 30)], 300), {"questions": 1, "pages": 0, "exercises": 0})
        self.assertEqual(blocks.fits([("pages", 200), ("exercises", 100), ("pages", 1)], 300), {"questions": 0, "pages": 1, "exercises": 1})

    def test_the_choice_of_last_time(self):
        self.study.change(goal=15)
        self.begin(720)
        self.focus(60)
        self.say("end")
        self.wait(24 * 3600)
        v = self.view()
        self.assertEqual((v["goal"], v["today"], v["last"], v["suggest"]), (10, 0, 720, 720), "a new day starts with the last choice, also when it is longer than the goal")
        self.begin(300)
        self.assertEqual(self.view()["last"], 300)

    def test_a_pause(self):
        self.begin(420)
        self.focus(200)
        self.say("stop", why="blur", place={"class": "M01-C01", "page": 2})
        self.wait(180)
        self.assertEqual({k: self.view()["open"][k] for k in ("active", "away", "place")}, {"active": 200, "away": 180, "place": {"class": "M01-C01", "page": 2}})
        self.say("go")
        self.focus(100)
        self.say("stop", why="blur")                                        # to the next page
        self.wait(4)
        self.say("go")
        self.focus(120)
        self.say("end")
        x = self.lines()[0]
        self.assertEqual((x["active"], x["longest"]), (420, 220), "all of the time, and the longest time without a pause")
        self.assertEqual([(p["why"], p["seconds"], p["after"]) for p in x["pauses"]], [("blur", 180, 200)])
        self.assertEqual(self.view()["today"], 7)

    def test_closed_and_opened_again(self):
        """The window, the study server and the computer were closed. The block, the page and the question are the same."""
        self.read("M01-C01")
        self.wait(26 * 3600)
        some = [q["id"] for q in self.study.round()["questions"]]
        self.assertGreater(len(some), 3)
        self.begin(420)
        self.focus(130)
        self.answer(some[0])
        self.say("stop", why="leave", place={"review": True})
        self.wait(3600)
        self.again()
        v = self.view()["open"]
        self.assertEqual((v["id"], v["active"], v["away"], v["to"]), (self.id, 130, 3600, "review"))
        self.assertEqual([q["id"] for q in self.study.round()["questions"]][0], some[1], "the question that was open comes first")
        self.say("go")
        self.focus(290)
        self.say("end")
        x = self.lines()[0]
        self.assertEqual((x["active"], x["how"], [(p["why"], p["seconds"]) for p in x["pauses"]]), (420, "done", [("leave", 3600)]))

    def test_no_last_message(self):
        """No electricity: nobody said that the page was closed."""
        self.begin(300)
        self.focus(100)
        self.wait(600)
        self.again()
        self.assertEqual(self.active, 100)
        self.say("go")
        self.focus(200)
        self.say("end")
        x = self.lines()[0]
        self.assertEqual((x["active"], x["longest"], [(p["why"], p["seconds"]) for p in x["pauses"]]), (300, 200, [("leave", 600)]))

    def test_a_long_read(self):
        """Nothing was pressed for 100 seconds, and the student says that they were reading: no pause."""
        self.begin(300)
        self.focus(60)
        self.say("stop", why="idle")
        self.wait(100)
        self.active += 100
        self.say("go")
        self.focus(140)
        self.say("end")
        x = self.lines()[0]
        self.assertEqual((x["active"], x["longest"], x["pauses"]), (300, 300, []))

    def test_the_computer_slept(self):
        self.begin(300)
        self.focus(60)
        self.wait(7200)
        self.say("stop", why="idle", ago=7190)                              # the page says so only when the computer is awake again
        self.assertEqual(self.view()["open"]["away"], 7190)
        self.wait(5)
        self.say("go")
        self.assertEqual([p["seconds"] for p in self.study.c.open_block["pauses"]], [7195])

    def test_no_connection_for_a_while(self):
        """The study server was closed, and the student went on: this is study, not a pause."""
        self.begin(300)
        self.focus(60)
        self.wait(150)
        self.active += 150
        self.say("go")
        self.assertEqual(self.study.c.open_block["pauses"], [])

    def test_messages_in_another_order(self):
        self.begin(420)
        self.focus(60)
        self.seq += 1
        late = self.seq
        self.active += 5
        self.say("go")
        blocks.change(self.study, {"do": "stop", "why": "blur", "id": self.id, "tab": self.tab, "seq": late, "active": 60})
        self.assertIsNone(self.study.c.open_block["paused"])
        self.assertEqual(self.view()["open"]["active"], 65, "never less than before")

    def test_two_windows(self):
        """A page of the course in a second window. The first window goes on where the second one stopped."""
        self.begin(420)
        self.focus(60)
        first, seq = self.tab, self.seq
        self.tab, self.seq = "page-2", 0
        self.say("go")
        blocks.change(self.study, {"do": "stop", "why": "blur", "id": self.id, "tab": first, "seq": seq + 1, "active": 60})
        self.assertIsNone(self.study.c.open_block["paused"], "the message of the first window is late: the second one goes on")
        self.focus(90)
        self.say("stop", why="leave")
        back = blocks.change(self.study, {"do": "go", "id": self.id, "tab": first, "seq": seq + 2, "active": 60})["open"]
        self.assertEqual(back["active"], 150)
        self.assertEqual(self.study.c.open_block["pauses"], [])

    def test_another_block(self):
        self.begin(420)
        self.focus(100)
        self.say("stop", why="hidden")
        self.wait(900)
        self.begin(300)
        x = self.lines()
        self.assertEqual([(b["planned"], b["active"], b["how"], b["pauses"]) for b in x], [(420, 100, "left", [])])
        self.assertEqual(x[0]["end"], (FIRST + timedelta(seconds=100)).isoformat(), "it was over when the student left")
        self.assertEqual(self.view()["open"]["active"], 0)
        self.begin(720)                                                     # changed at once: nothing was studied
        self.assertEqual(len(self.lines()), 1)
        self.assertEqual(blocks.change(self.study, {"do": "go", "id": x[0]["id"], "active": 50, "tab": "old", "seq": 1})["open"]["active"], 0, "a page with the old block does not touch the new one")

    def test_the_next_day(self):
        self.begin(420)
        self.focus(200)
        self.say("stop", why="leave")
        self.wait(24 * 3600)
        v = self.view()
        self.assertEqual((v["open"], v["today"], v["last"]), (None, 0, 420))
        self.assertEqual([(x["how"], x["active"]) for x in self.lines()], [("left", 200)])
        self.assertEqual(self.study.state()["dash"]["weeks"][0]["minutes"], 3, "it still counts for the week")
        self.assertEqual(blocks.change(self.study, {"do": "last"}), {}, "no page about yesterday")

    def test_over_midnight(self):
        self.at = datetime(2027, 1, 5, 3, 57)
        self.begin(420)
        self.focus(240)                                                     # a study day starts at 4
        self.assertEqual(self.view()["open"]["active"], 240)

    def test_an_exam_is_no_part_of_it(self):
        for c in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(c)
        self.wait(24 * 3600)
        self.begin(300)
        self.focus(60)
        self.say("stop", why="leave", place={"review": True})
        paper = exam.start(self.study, "M01")
        answers = {q["id"]: {"given": self.study.c.questions[q["id"]]["right"], "seconds": 30} for q in paper["questions"] if self.study.c.questions[q["id"]]["right"]}
        self.wait(600)
        exam.send(self.study, {"exam": paper["exam"], "part": paper["part"], "answers": answers})
        line = [e for e in self.study.c.history if e.get("place") == "exam"]
        self.assertEqual({e["seconds"] for e in line if e["question"] in answers}, {30}, "the time of the exam is its own")
        v = self.view()
        self.assertEqual(v["open"]["active"], 60, "and the block waits")
        self.assertEqual(v["today"], round((60 + sum(e.get("active", e["seconds"]) for e in line)) / 60), "both are time of study")
        self.say("go")
        self.focus(240)
        self.say("end")
        last = blocks.change(self.study, {"do": "last"})
        self.assertEqual((last["questions"], last["active"]), (0, 300))

    def test_a_question_without_an_answer(self):
        """The engine takes the normal time for it. The student gets only the time that they really needed."""
        for c in ("M01-C01", "M01-C02", "M01-C03"):
            self.read(c)
        self.wait(24 * 3600)
        paper, answers = exam.start(self.study, "M01"), {}
        for n, q in enumerate(paper["questions"]):
            visit = {"attemptId": f"attempt-{n}", "sessionId": "session-1", "startedAt": self.at.astimezone().isoformat(), "elapsed": 80, "active": 80}
            self.study.activity({**visit, "kind": "answer", "place": "exam", "question": q["id"], "state": "finish", "seq": 2})
            right = self.study.c.questions[q["id"]]["right"]
            if n % 3 and right:
                answers[q["id"]] = {"given": right, "seconds": 80, **visit}
        exam.send(self.study, {"exam": paper["exam"], "part": paper["part"], "answers": answers})
        self.assertGreater(len(paper["questions"]) - len(answers), 2)
        self.assertEqual(self.view()["today"], round(80 * len(paper["questions"]) / 60))
        self.assertTrue(all(e["seconds"] == e["expected"] for e in self.study.c.history if e.get("place") == "exam" and not e["given"]))

    def test_every_second_once(self):
        """A page that was open before the block and stays open after it."""
        day = self.at.astimezone().isoformat()
        visit = lambda n, active, focus, **more: {"sessionId": "session-1", "attemptId": f"attempt-{n}", "startedAt": day, "elapsed": 3000, "active": active, "focus": focus, "class": "M01-C01", "page": n, **more}
        self.begin(300)
        self.focus(300)
        self.say("end")
        self.study.page("M01-C01", 1, 500, visit(1, 500, 300))
        self.study.activity(visit(1, 500, 300, kind="reading", state="finish", seq=3))
        self.study.activity(visit(2, 100, 0, kind="reading", state="pause", seq=1))
        s = self.study.state()
        self.assertEqual((s["dash"]["block"]["today"], s["dash"]["weeks"][0]["minutes"]), (10, 10), "300 in the block, 200 and 100 outside")
        self.assertEqual(self.study.c.history[-1]["focus"], 300)

    def test_what_fits(self):
        v = self.view()
        self.assertEqual((v["to"], [x["seconds"] for x in v["lengths"]]), ("M01-C01", [300, 420, 720]))
        self.assertTrue(all(x["pages"] and not x["questions"] for x in v["lengths"]), "nothing to review yet")
        self.read("M01-C01")
        self.read("M01-C02")
        self.wait(26 * 3600)
        due, v = len(self.study.review()), self.view()
        some = [x["questions"] for x in v["lengths"]]
        self.assertEqual(v["to"], "review")
        self.assertTrue(0 < some[0] < some[1] < some[2] <= due, (some, due))
        self.assertTrue(all(x["pages"] == 0 for x in v["lengths"] if x["questions"] < due), "first the whole review")
        self.begin(300)
        self.focus(300)
        self.say("end")
        self.assertEqual(len(self.study.review()), due, "what did not fit is still there")

    def test_the_rhythm_of_the_student(self):
        self.read("M01-C01")
        self.read("M01-C02")
        self.wait(26 * 3600)
        normal = self.view()["lengths"][0]["questions"]
        for q in self.study.review()[:6]:
            self.answer(q["id"], seconds=300)
        slow = self.view()["lengths"][0]["questions"]
        self.assertLess(slow, normal)
        self.assertGreater(slow, 0)
        self.assertEqual(blocks.rhythm(self.study.c.history[-4:], "answer"), 1, "too few answers say nothing")

    def test_the_page_after_a_block(self):
        self.read("M01-C01")
        for n in range(1, 3):                                               # two right days
            self.wait(26 * 3600)
            self.do_review()
        self.wait(4 * 24 * 3600)
        due = self.study.review()
        k = due[0]["kts"][0]
        mine = [q for q in due if q["kts"][0] == k]
        self.assertEqual(len(mine), 3, "the last check")
        self.begin(420)
        self.focus(60)
        for q in mine:
            self.answer(q["id"])
        self.study.page("M01-C02", 1, 24)
        wrong = next(q for q in due if q["kts"][0] != k)
        self.answer(wrong["id"], False)
        self.focus(360)
        self.say("go", place={"class": "M01-C02", "page": 2})
        self.say("end")
        x = blocks.change(self.study, {"do": "last"})
        self.assertEqual((x["how"], x["questions"], x["right"], x["pages"], x["place"], x["ago"]), ("done", 4, 3, 1, {"class": "M01-C02", "page": 2}, 0))
        self.assertEqual(x["of"], sum(len(ch["topics"]) for ch in self.study.c.classes["M01-C02"]["chapters"]))
        self.assertEqual((x["won"], x["kts"][0]), ([k], k))
        self.assertIn(wrong["kts"][0], x["kts"])

    def test_bad_messages(self):
        for seconds in (7, 7.0, 420.0, "420", None, True, [420], {}):
            with self.assertRaises(Wrong):
                blocks.change(self.study, {"do": "start", "seconds": seconds})
        with self.assertRaises(Wrong):
            blocks.change(self.study, {"do": "stay"})
        self.assertEqual(blocks.change(self.study, {"do": "go", "id": "x"}), {"open": None})
        self.begin(420)
        for odd in (None, "x", -5, float("nan"), [], {}, True, 10 ** 30):
            self.say("go", active=odd, place=odd, session=odd, why=odd, ago=odd)
            self.say("stop", active=odd, place={"class": odd, "page": odd}, why=odd, ago=odd)
            self.assertTrue(self.view()["open"])
        self.assertEqual(self.view()["open"]["active"], 420 + blocks.MOST, "never more than a page can really send")
        blocks.change(self.study, {"do": "go", "id": self.id, "tab": ["x"], "seq": "9", "active": 1})
        self.assertEqual(Course(self.folder).problems, [])


class OldCourse(WithBlocks):
    PROGRESS = True

    def test_nothing_is_missing(self):
        """A course from before the blocks: the same progress, and the page asks how long the student has."""
        for name in ("blocks.jsonl", "open-block.json"):
            (self.folder / "progress" / name).unlink(missing_ok=True)
        self.study = Study(self.folder, self.tick)
        history = self.text("history.jsonl")
        v = self.view()
        self.assertEqual((v["open"], v["last"], v["suggest"], v["today"]), (None, None, None, 0))
        self.assertEqual((self.text("blocks.jsonl"), self.text("open-block.json"), self.text("history.jsonl")), ("", "", history))

    def test_damaged(self):
        """A damaged file is a problem with its line, and the student can go on."""
        odd = (None, [], "", "x", -1, True, {"a": 1}, [{"a": 1}], "0001-01-01T00:00:00", "2027-01-04T19:00:00+00:00", 10 ** 30, float("inf"))
        path = self.folder / "progress/blocks.jsonl"
        good = self.lines()
        self.assertGreater(len(good), 2)
        for key in good[0]:
            for value in odd:
                path.write_text(json.dumps(good[0] | {key: value}) + "\n" + json.dumps(good[1]) + "\n", "utf-8")
                self.study.load()
                if len(self.study.c.blocks) > 1:                            # this value is possible: then the pages must work with it
                    self.assertTrue(self.view()["goal"], (key, value))
        self.assertTrue(self.view()["goal"], "and without the line, too")
        path = self.folder / "progress/open-block.json"
        self.begin(420)
        self.focus(30)
        good = json.loads(path.read_text("utf-8"))
        for key in good:
            for value in odd:
                path.write_text(json.dumps(good | {key: value}), "utf-8")
                self.study.load()
                if self.study.c.open_block:
                    self.assertTrue(self.view()["goal"], (key, value))
                    self.say("go")
        path.write_text("{", "utf-8")
        self.study.load()
        self.assertIsNone(self.view()["open"])
        self.assertLessEqual({p.file for p in Course(self.folder).problems}, {"progress/blocks.jsonl", "progress/open-block.json"})


class Messages(WithBlocks):
    def test_the_answers_go_on(self):
        """Pages and answers are saved as always, with a block or without one."""
        self.begin(300)
        self.focus(30)
        self.study.page("M01-C01", 1, 24)
        q = self.study.c.questions["percentage-e1"]
        self.assertTrue(self.study.answer(q["id"], given(q), 20, "class")["right"])
        self.assertEqual([e["type"] for e in self.study.c.history], ["page", "answer"])
        self.assertEqual(self.view()["today"], 1, "30 in the block, and 44 that no block knows")


if __name__ == "__main__":
    unittest.main()
