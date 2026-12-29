"""The pages in 6-site."""
import json
import os
import re
import shutil
import subprocess
import unittest

from study_help import HERE, WithCourse
from parts import site                                                      # noqa: E402
from parts.files import Course                                              # noqa: E402


def everything(folder):
    return {p.relative_to(folder).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns) for p in folder.rglob("*") if p.is_file()}


class Build(WithCourse):
    PROGRESS = True

    def test_twice(self):
        """Made again as often as you like: `progress` and the course never change."""
        rest = lambda: {k: v for k, v in everything(self.folder).items() if not k.startswith("6-site/")}
        before = rest()
        self.assertRegex(site.build(Course(self.folder))[0], r"Built: M01, M02, M03\. 7 classes, \d+ images")
        first = everything(self.folder / "6-site")
        self.assertFalse(site.stale(Course(self.folder)))
        site.build(Course(self.folder))
        second = everything(self.folder / "6-site")
        self.assertEqual({k: v[0] for k, v in first.items()}, {k: v[0] for k, v in second.items()})
        self.assertEqual([k for k in first if first[k] != second[k] and k != "course.js" and not k.endswith(".woff2")], [], "nothing is written again")
        self.assertEqual(rest(), before)
        os.utime(self.folder / "4-knowledge/kt.txt")
        os.utime(self.folder / "6-site/course.js", (1, 1))
        self.assertTrue(site.stale(Course(self.folder)))

    def test_no_solution(self):
        site.build(Course(self.folder))
        c = Course(self.folder)
        for cid in c.classes:
            text = (self.folder / f"6-site/{cid}.html").read_text("utf-8")
            data = json.loads(re.search(r"App\.lesson = (.*);\nStart", text, re.S)[1])
            asked = [s["q"]["id"] for s in data["steps"] if s["kind"] == "exercise"]
            self.assertTrue(asked)
            for q in asked:
                self.assertNotIn(json.dumps(c.questions[q]["why"], ensure_ascii=False)[1:-1], text)
                self.assertNotIn('"right"', text)
        self.assertNotIn("history", (self.folder / "6-site/course.js").read_text("utf-8")[:3000])

    def test_nothing_from_outside(self):
        site.build(Course(self.folder))
        for p in (self.folder / "6-site").glob("*.*"):
            if p.suffix in (".html", ".js", ".css"):
                found = set(re.findall(r"https?://[^\s\"'`)<]+", p.read_text("utf-8"))) - {"http://www.w3.org/2000/svg", "http://www.w3.org/1998/Math/MathML"}
                self.assertEqual(found, set(), p.name)

    def test_no_window_of_the_browser(self):
        """A native window stops everything, looks like an error and swallows the next click. The pages have their own ones."""
        for p in site.ASSETS.glob("*.js"):
            self.assertNotRegex(p.read_text("utf-8"), r"(?<![\w.])(?:window\.)?(?:alert|confirm|prompt)\(", p.name)

    def test_the_pages_are_correct_code(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("no node here")
        site.build(Course(self.folder))
        for name in ("site.js", "course.js"):
            done = subprocess.run([node, "--check", str(self.folder / "6-site" / name)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_dangerous_text(self):
        """A text of the student can look like code. It stays a text."""
        self.assertEqual(json.loads(site.js("</script><!--\u2028x")), "</script><!--\u2028x")
        self.assertNotRegex(site.js("</script><!--\u2028x"), r"</script|<!--|\u2028")
        path = self.folder / "course.json"
        d = json.loads(path.read_text("utf-8")) | {"name": 'A "<b>" & </script><script>alert(1)</script>'}
        path.write_text(json.dumps(d), "utf-8")
        site.build(Course(self.folder))
        for p in (self.folder / "6-site").glob("*.html"):
            self.assertNotIn("<script>alert", p.read_text("utf-8"))


class Partly(WithCourse):
    def test_one_module(self):
        """A large course: the student starts with module 1 while Claude writes module 2."""
        for name in ("5-questions/M02.txt", "5-questions/M03.txt"):
            (self.folder / name).unlink()
        shutil.rmtree(next((self.folder / "3-course").glob("M03*")))
        c = Course(self.folder)
        self.assertIn("Built: M01. ", site.build(c)[0])
        self.assertEqual(sorted(p.stem for p in (self.folder / "6-site").glob("M*.html")), [f"M01-C0{n}" for n in range(1, len(c.index["modules"][0]["classes"]) + 1)])
        self.assertEqual([m["ready"] for m in site.static(c)[0]["modules"]], [True, False, False])

    def test_a_class_that_is_gone(self):
        site.build(Course(self.folder))
        (self.folder / "6-site/M09-C01.html").write_text("old", "utf-8")
        (self.folder / "6-site/notes.html").write_text("not ours", "utf-8")
        site.build(Course(self.folder))
        self.assertFalse((self.folder / "6-site/M09-C01.html").exists())
        self.assertTrue((self.folder / "6-site/notes.html").exists())

    def test_without_the_files(self):
        """The student moved their files away: the text of the page stands there instead of the image."""
        shutil.rmtree(self.folder / "1-sources")
        shutil.rmtree(self.folder / "6-site", ignore_errors=True)
        c = Course(self.folder)
        lines = site.build(c)
        self.assertIn(" 0 images", lines[0])
        source = site.originals(c, self.folder / "6-site")
        self.assertTrue(source and all(x["lines"] and "img" not in x for x in source.values()))

    def test_without_a_profile(self):
        """Message 2 was skipped: neutral pictures."""
        (self.folder / "profile.json").unlink()
        path = self.folder / "3-course/journey.md"
        path.write_text(re.sub(r"(?m)^icons:.*\n", "", path.read_text("utf-8")), "utf-8")
        site.build(Course(self.folder))
        c = Course(self.folder)
        c.journey["icons"] = None
        data = site.static(c)[0]
        self.assertGreaterEqual(len(data["icons"]), 6)
        from parts.files import icons
        self.assertLessEqual(set(data["icons"]), set(icons()))


class Languages(WithCourse):
    def test_every_course(self):
        for name in ("el-corazon", "independencia-do-brasil"):
            to = self.home / name
            shutil.copytree(HERE / "courses" / name, to)
            c = Course(to)
            self.assertEqual(len(site.build(c)), 1, name)
            self.assertIn(f'lang="{c.course["language"]}"', (to / "6-site/index.html").read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
