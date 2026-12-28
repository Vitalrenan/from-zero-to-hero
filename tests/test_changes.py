"""A course that is in use changes. After every change the answers of the student are the same, letter by letter."""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

from study_help import HERE, WithCourse

from parts import changes, courses, engine, site
from parts.extract import Raw
from parts.files import Course
from parts.limits import of
from parts.study import Study

COMMAND = HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts" / "mastery.py"


class Used(WithCourse):
    """A course with three weeks of answers."""
    PROGRESS = True

    def setUp(self):
        super().setUp()
        self.before = self.saved()
        self.files = self.course_files()

    def saved(self):
        return {p.name: p.read_bytes() for p in (self.folder / "progress").glob("*.json*") if p.name != "mastery.json"}

    def course_files(self):
        return {p.relative_to(self.folder).as_posix(): p.read_bytes() for d in ("3-course", "4-knowledge", "5-questions") for p in (self.folder / d).rglob("*") if p.is_file()}

    def rewritten(self):
        now = self.course_files()
        return sorted(k for k in now if now[k] != self.files.get(k))

    def problems(self):
        return [p.text for p in of(Course(self.folder))]

    def run_it(self, *args):
        done = subprocess.run([sys.executable, str(COMMAND), *args], cwd=self.folder, capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout + done.stderr


class Files(Used):
    def pages(self, change):
        """The PDF of the student has other pages now, as `extract` would store them. `change` gets [(old number or None, title, text)]."""
        raw = Raw(self.folder)
        was = raw.read("S01")
        rows = change([(w, t, x) for w, (t, x, _) in was.items()])
        moved, fresh, after = {}, [], []
        for n, (old, title, text) in enumerate(rows, 1):
            w = f"S01-p{n}"
            after.append((w, title, text))
            if old is None or old.startswith("new "):
                fresh.append(w)
            elif old != w:
                moved[old] = w
        raw.store("S01", after)
        raw.report["S01"] = [re.sub(r"\d+ pages", f"{len(after)} pages", raw.report["S01"][0]), *(f"{w} | text ✔" for w, _, _ in after)]
        raw.save()
        return changes.after_extract(self.folder, {*was, *Raw(self.folder).read("S02")}, moved, fresh)

    def test_a_page_comes_in(self):
        old = Course(self.folder)
        out = self.pages(lambda r: [*r[:4], (None, "A new page", "Something about interest."), *r[4:]])
        new = Course(self.folder)
        shift = lambda w: f"S01-p{int(w[5:]) + 1}" if w.startswith("S01-p") and int(w[5:]) > 4 else w
        for k, q in old.questions.items():
            self.assertEqual([shift(w) for w in q["from"]], new.questions[k]["from"], k)
            self.assertEqual({x: q[x] for x in ("q", "right", "wrong", "why")}, {x: new.questions[k][x] for x in ("q", "right", "wrong", "why")})
        for (path, a), (_, b) in zip(changes.topics(old), changes.topics(new)):
            self.assertEqual([shift(w) for w in a["from"]], b["from"], path)
        self.assertEqual(len(self.problems()), 1, self.problems())
        self.assertIn("S01-p5: in no module", self.problems()[0])
        self.assertIn("new numbers", out[0])
        self.assertEqual(changes.waiting(self.folder), {}, "nothing that the course uses changed")
        self.assertEqual(self.saved(), self.before)

    def test_a_page_goes_out(self):
        used = changes.where_used(Course(self.folder), "S01-p6")
        self.pages(lambda r: [*r[:5], *r[6:]])
        self.assertEqual(changes.waiting(self.folder), {"S01-p90006": "gone"})
        text = "\n".join(changes.listing(self.folder))
        self.assertIn("S01-p90006 | gone (page 6 of the old file)", text)
        self.assertEqual(len(text.split("\n")), len(used) + 1)
        self.assertTrue(all("S01-p90006" in p for p in self.problems()), self.problems())
        self.assertEqual(self.saved(), self.before)

    def test_a_page_changes(self):
        self.pages(lambda r: [("new " + w if w == "S01-p6" else w, t, x + ("\nOne more line." if w == "S01-p6" else "")) for w, t, x in r])
        self.assertEqual(changes.waiting(self.folder), {"S01-p6": "changed"})
        self.assertEqual(self.rewritten(), [], "Claude looks first, and nothing is written again by itself")
        code, text = self.run_it("status")
        self.assertIn("1 pages changed in the files", text)
        code, text = self.run_it("changes", "--done", "S01-p6")
        self.assertIn("No changed page waits", text)
        self.assertFalse((self.folder / changes.FILE).exists())
        self.assertEqual(self.saved(), self.before)

    def test_a_new_file(self):
        (self.folder / "1-sources" / "more.txt").write_text("Interest is the price of money. The bank pays interest to you for the money that you leave there, and you pay it for a loan.", "utf-8")
        _, text = self.run_it("extract")
        self.assertIn("S05 more.txt", text)
        self.assertTrue(any("S05: in no module" in p for p in self.problems()), self.problems())
        self.assertEqual((self.rewritten(), self.saved()), ([], self.before))


class Marks(Used):
    def test_the_way_of_a_mark(self):
        self.study.mark("fees-e1", "Which fee?")
        code, text = self.run_it("marks")
        self.assertIn('fees-e1 | not clear', text)
        self.assertIn('"Which fee?"', text)
        self.assertIn("5-questions/M02.txt:", text)
        self.assertIn("marks  1 from", self.run_it("status")[1])
        self.assertEqual(self.run_it("marks", "--solve", "fees-e1")[0], 1, "it needs a text")
        self.assertIn("Solved", self.run_it("marks", "--solve", "fees-e1", "--text", "the fee has a name now")[1])
        self.assertIn("Nothing is marked", self.run_it("marks")[1])
        self.assertIn("no open mark", self.run_it("marks", "--solve", "fees-e1", "--text", "again")[1])
        self.assertEqual(self.saved()["history.jsonl"], self.before["history.jsonl"])
        self.assertTrue(self.saved()["marks.jsonl"].startswith(self.before["marks.jsonl"]))

    def test_a_wrong_question(self):
        q = next(e["question"] for e in reversed(self.study.c.history) if e["type"] == "answer" and not e["right"] and e["place"] == "review")
        without = [e for e in self.study.c.history if e.get("question") != q]
        look = lambda kts: engine.mastery(kts, list(self.study.kts), self.study.today, None)
        self.assertNotEqual(look(self.study.replay()), look(engine.replay(without)))
        n = changes.solve(self.study, q, "the solution was wrong", void=True)
        self.assertGreater(n, 0)
        self.assertEqual(look(Study(self.folder, self.clock).replay()), look(engine.replay(without)))
        self.assertEqual(self.saved()["history.jsonl"], self.before["history.jsonl"])

    def test_a_page_has_no_answers(self):
        with self.assertRaises(ValueError):
            changes.solve(self.study, "loan", "x", void=True)

    def test_no_problem_after_it(self):
        self.study.mark("loan", "What is a loan?")
        self.assertIn("  source: ", "\n".join(changes.marks(self.study)))
        changes.solve(self.study, "loan", "ação ✔")
        self.assertEqual(self.problems(), [])


class Interests(Used):
    def test_new_ones(self):
        path = self.folder / "profile.json"
        d = json.loads(path.read_text("utf-8"))
        old = d["hobbies"][0]["name"]
        d["hobbies"][0] = {"name": "sailing", "level": "deep"}
        path.write_text(json.dumps(d), "utf-8")
        self.assertTrue(any(f"`{old}` is no answer" in p for p in self.problems()))
        path.write_text(json.dumps({**d, "before": [old]}), "utf-8")
        self.assertEqual(self.problems(), [])
        self.assertEqual((self.rewritten(), self.saved()), ([], self.before))
        path.write_text(json.dumps({**d, "before": "x"}), "utf-8")
        self.assertTrue(any("`before` has the names" in p for p in self.problems()))


class NewVersion(Used):
    def formats(self, step):
        return mock.patch.multiple(changes, FORMAT=2, STEPS={1: step})

    def test_a_new_format(self):
        def step(folder):
            p = folder / "4-knowledge/kt.txt"
            p.write_text(p.read_text("utf-8") + "# new\n", "utf-8")
        old = (self.folder / "4-knowledge/kt.txt").read_text("utf-8")
        with self.formats(step):
            self.assertIn("progress did not change", changes.convert(self.folder)[0])
            self.assertEqual(changes.convert(self.folder), [])
        self.assertEqual(json.loads((self.folder / "course.json").read_text("utf-8"))["format"], 2)
        self.assertEqual((self.folder / ".before-format-2/4-knowledge/kt.txt").read_text("utf-8"), old)
        self.assertEqual(self.saved(), self.before)
        self.assertEqual(courses.find(self.home), [self.folder], "the copy is no course")

    def test_it_goes_wrong(self):
        def step(folder):
            (folder / "4-knowledge/kt.txt").write_text("half", "utf-8")
            raise OSError("the computer is full")
        with self.formats(step), self.assertRaises(OSError):
            changes.convert(self.folder)
        self.assertEqual((self.rewritten(), self.saved()), ([], self.before))
        self.assertEqual(json.loads((self.folder / "course.json").read_text("utf-8"))["format"], 1)

    def test_made_by_a_newer_one(self):
        path = self.folder / "course.json"
        path.write_text(json.dumps(json.loads(path.read_text("utf-8")) | {"format": 9}), "utf-8")
        code, text = self.run_it("status")
        self.assertEqual(code, 1)
        self.assertIn("Update the skill first. Nothing was changed.", text)

    def test_the_pages_are_made_again(self):
        c = Course(self.folder)
        site.build(c)
        self.assertFalse(site.stale(c))
        with mock.patch.object(site, "maker", lambda: "another"):
            self.assertTrue(site.stale(c))
        self.assertEqual(self.saved(), self.before)

    def test_the_skill_has_a_new_place(self):
        path = courses.start_file(self.folder)
        self.assertIsNone(courses.moved_skill(self.folder))
        good = path.read_bytes()
        path.write_bytes(good.replace(b"mastery.py", b"old" + os.sep.encode() + b"mastery.py"))
        self.assertIn("made again", courses.moved_skill(self.folder))
        self.assertEqual(path.read_bytes(), good)

    def test_a_plugin_that_was_updated(self):
        """The start file was made by 1.9.0. Then 1.10.0 comes, and later 1.9.0 is deleted."""
        plugin = self.folder / "my home" / "plugins" / "cache" / "market" / "from-zero-to-hero"
        for version in ("1.9.0", "1.10.0"):
            scripts = plugin / version / "skills" / "from-zero-to-hero" / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "beside.py").write_text(f"V = '{version}'", "utf-8")
            (scripts / "mastery.py").write_text("import sys, beside\nprint(beside.V, *sys.argv[1:])", "utf-8")
        path = courses.start_file(self.folder, plugin / "1.9.0/skills/from-zero-to-hero/scripts/mastery.py")

        def click():
            done = subprocess.run(["cmd", "/c", str(path)] if os.name == "nt" else [str(path)], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
            return done.stdout + done.stderr
        self.assertIn("1.10.0 serve", click())
        shutil.rmtree(plugin / "1.9.0")
        self.assertIn("1.10.0 serve", click())
        self.assertIsNone(courses.moved_skill(self.folder))
        shutil.rmtree(plugin / "1.10.0")
        self.assertIn("Install it again", click())
        self.assertIn("made again", courses.moved_skill(self.folder))


class Published(unittest.TestCase):
    def test_the_same_version_everywhere(self):
        repo = HERE.parent
        plugin = json.loads((repo / "plugin/.claude-plugin/plugin.json").read_text("utf-8"))
        shop = json.loads((repo / ".claude-plugin/marketplace.json").read_text("utf-8"))["plugins"][0]
        code = (repo / "plugin/skills/from-zero-to-hero/scripts/mastery.py").read_text("utf-8")
        self.assertIn(f'VERSION = "{plugin["version"]}"', code)
        self.assertIn(f"## {plugin['version']}\n", (repo / "CHANGES.md").read_text("utf-8"))
        self.assertEqual((shop["name"], shop["source"]), (plugin["name"], "./plugin"))
        self.assertNotIn("version", shop, "only plugin.json has the version")


if __name__ == "__main__":
    unittest.main()
