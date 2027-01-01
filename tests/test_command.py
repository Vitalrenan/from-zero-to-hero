"""The command as Claude and the student use it: every call is a new process."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "plugin/skills/from-zero-to-hero"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from parts import files                                                     # noqa: E402
from parts.setup import TYPES, look                                         # noqa: E402


def run(*args, folder=None):
    done = subprocess.run([sys.executable, str(SCRIPTS / "mastery.py"), *map(str, args)], cwd=folder, capture_output=True,
                          text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "0"})
    return done.returncode, done.stdout + done.stderr


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="mastery-test-"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def put(self, path, text="x"):
        path = self.folder / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
        return path


class New(Folder):
    def test_a_course(self):
        note, picture = self.put("my files/notes.txt", "Olá, ação"), self.put("my files/photo one.jpg")
        self.put("my files/song.mp3")
        self.put("my files/.hidden.txt")
        twin = self.put("other/notes.txt", "the second one")
        before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (note, picture, twin)}
        exam = (date.today() + timedelta(days=50)).isoformat()
        code, text = run("new", "Independência do Brasil", "--goal", "exam", "--exam-date", exam, "--minutes", "30",
                         "--files", self.folder / "my files", twin, "--in", self.folder)
        self.assertEqual(code, 0, text)
        self.assertIn("3 files copied", text)
        self.assertIn("not copied: song.mp3", text)
        course = self.folder / "independencia-do-brasil"
        self.assertEqual(sorted(p.name for p in course.iterdir() if p.is_dir()),
                         ["1-sources", "2-raw-content", "3-course", "4-knowledge", "5-questions", "6-site", "progress"])
        self.assertEqual(sorted(p.name for p in (course / "1-sources").iterdir()), ["notes (2).txt", "notes.txt", "photo one.jpg"])
        for p, (content, time) in before.items():
            self.assertEqual((p.read_bytes(), p.stat().st_mtime_ns), (content, time), "the files of the student never change")
        d = json.loads((course / "course.json").read_text("utf-8"))
        self.assertEqual((d["name"], d["language"], d["exam_date"], d["minutes_a_day"], d["port"]),
                         ("Independência do Brasil", None, exam, 30, 8770))
        self.assertEqual(files.Course(course).problems, [])
        start = next(course.glob("Start studying*")).read_text("utf-8")
        self.assertIn("mastery.py", start)
        self.assertNotIn(str(Path.home()), start, "no personal folder name in the file")

        code, text = run("new", "Independência do Brasil", "--goal", "school", "--in", self.folder)
        self.assertNotEqual(code, 0)
        self.assertIn("exists already", text)
        self.assertEqual(json.loads((course / "course.json").read_text("utf-8")), d)

        self.assertEqual(run("new", "Second course", "--goal", "curiosity", "--in", self.folder)[0], 0)
        self.assertEqual(json.loads((self.folder / "second-course/course.json").read_text("utf-8"))["port"], 8771, "both sites can be open")

    def test_local_skills_are_not_study_material(self):
        from parts.setup import types_in
        self.put("week one/notes.txt")
        self.put(".claude/skills/from-zero-to-hero/SKILL.md")
        self.put(".agents/skills/from-zero-to-hero/references/changes.md")
        self.put("week one/.agents/skills/example/assets/license.txt")
        self.assertEqual(types_in([self.folder]), {".txt": 1})
        code, text = run("new", "Study", "--goal", "school", "--files", ".", folder=self.folder)
        self.assertEqual(code, 0, text)
        self.assertEqual([p.name for p in (self.folder / "study/1-sources").iterdir()], ["notes.txt"])

    def test_nothing_is_made_after_a_mistake(self):
        year = date.today().year
        for args, message in ((("--files", self.folder / "gone.pdf"), "Not found"), (("--exam-date", "14/03/2027"), "must look like"),
                              (("--exam-date", f"{year - 1}-12-31"), f"Is it {year}-12-31?"), (("--exam-date", "2024-02-29"), "-02-29?"),
                              (("--minutes", "25"), "invalid choice"), (("--language", "fr"), "invalid choice")):
            code, text = run("new", "A course", "--goal", "exam", "--in", self.folder, *args)
            self.assertNotEqual(code, 0)
            self.assertIn(message, text)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_names(self):
        from parts.courses import folder_name
        for name, want in (("El corazón", "el-corazon"), ("Biology: BIO-101!", "biology-bio-101"), ("Física & Química 2", "fisica-quimica-2"), ("日本", "course")):
            self.assertEqual(folder_name(name), want)


class StatusAndCheck(Folder):
    def test_the_way_of_a_course(self):
        """`status` always knows the next step."""
        self.assertIn("No course in this folder", run("status", folder=self.folder)[1])
        run("new", "Money basics", "--goal", "exam", "--in", self.folder)
        course, sample = self.folder / "money-basics", HERE / "courses/money-basics"

        def after(*names, **change):
            for name in names:
                (course / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(sample / name, course / name)
            if change:
                d = json.loads((course / "course.json").read_text("utf-8")) | change
                (course / "course.json").write_text(json.dumps(d, indent=2), "utf-8")
            return run("status", folder=self.folder)[1]

        self.assertIn("step 1: put the files", after())
        for name in ("money-basics.pdf", "savings.xlsx", "whiteboard.jpg", "words.txt"):
            self.put(f"money-basics/1-sources/{name}")
        self.assertIn("step 1: `extract` (not read yet: money-basics.pdf, savings.xlsx, whiteboard.jpg, words.txt)", after())
        raw = [f"2-raw-content/{p.name}" for p in (sample / "2-raw-content").glob("S*.md")]
        self.assertIn("step 2: the language of the course is not clear", after(*raw, "2-raw-content/report.md"))
        self.assertIn("step 3: write the syllabus", after(language="en"))
        report = course / "2-raw-content/report.md"
        good = report.read_text("utf-8")
        report.write_text(good.replace("S01-p12 | text ✔ | picture ✔", "S01-p12 | text ✔ | picture: later"), "utf-8")
        self.assertIn("raw content (23 pages, 1 with pictures that you have not seen)", after())
        self.assertIn("step 2: `extract` names the images", after())
        self.put("money-basics/2-raw-content/new.md", "## S01-p12\n> Picture: four columns")
        self.assertIn("step 2: `extract`, so your notes", after())
        (course / "2-raw-content/new.md").unlink()
        report.write_text(good, "utf-8")
        text = after("3-course/index.md", "profile.json")
        self.assertIn("step 3: `check course`, `show syllabus`, then stop until the student says yes", text)
        self.assertRegex(text, r"time   With 20 minutes a day, reviews included, you finish the classes around \d+ [A-Z]")
        self.assertIn("step 4", after(approved="2026-12-07"))
        text = after("3-course/journey.md")
        self.assertIn("step 5: write the KTs 4-knowledge/kt.txt", text)
        kts, path = (sample / "4-knowledge/kt.txt").read_text("utf-8"), course / "4-knowledge/kt.txt"
        path.write_text(kts[:kts.index("# M02-C01")], "utf-8")
        for c in sorted((sample / "3-course/M01-interest").iterdir()):
            self.assertIn(f"step 6: write the pages of M01-{c.name[:3]}", after())
            after(c.relative_to(sample))
        (course / "5-questions/M01.txt").write_text("x", "utf-8")
        (course / "6-site/M01.html").write_text("x", "utf-8")
        self.assertIn("M01 ready to study\n  next   step 5: write the KTs of M02 (Loans)", after(), "a large course: module by module")
        for name in ("5-questions/M01.txt", "6-site/M01.html"):
            (course / name).unlink()
        text = after("4-knowledge/kt.txt")
        self.assertIn("25 KTs", text)
        self.assertIn("step 7: write the questions of M01 (Interest): 14 KTs with 2 easy, 4 medium, 3 hard each", text)
        text = after("5-questions/M01.txt", "4-knowledge/compare.txt")
        self.assertIn("step 8: `check`, `build` M01 (Interest)", text)
        code, text = run("build", "M01", folder=self.folder)
        self.assertEqual(code, 0, text)
        self.assertIn("Built: M01. 3 classes, 0 images", text)
        self.assertIn("No image of S01-p14, but a page", text, "the files in this test are empty")
        self.assertIn("M01 ready to study\n  next   step 6: write the pages of M02-C01", after())
        self.put("money-basics/progress/settings.json", '{"feeling": {"M01-C01": "hard", "M01-C02": 7}}')
        self.assertIn("feels  M01-C01: too hard. Fit", after())
        self.assertIn("11 of 25 KTs mastered", after("progress/history.jsonl"))
        after("5-questions/M02.txt", "5-questions/M03.txt", "4-knowledge/compare.txt")
        self.assertEqual(run("check", folder=self.folder), (0, "Made again in 4-knowledge: graph.md, coverage.md, map.json\nNo problem found.\n"))
        self.assertEqual(run("check", folder=self.folder), (0, "No problem found.\n"), "nothing new: nothing is written")

    def test_check(self):
        course = self.folder / "el-corazon"
        shutil.copytree(HERE / "courses/el-corazon", course)
        self.assertEqual(run("check", folder=course), (0, "No problem found.\n"))
        path = course / "4-knowledge/kt.txt"
        path.write_text(path.read_text("utf-8").replace("pulso | El pulso | concept", "pulso | El pulso | konzept"), "utf-8")
        line = path.read_text("utf-8").split("\n").index("pulso | El pulso | konzept | latido, aorta | |") + 1
        code, text = run("check", folder=course)
        self.assertEqual(code, 1)
        self.assertIn(f"4-knowledge/kt.txt:{line}  `konzept` is not a type. Known: fact, concept, how-to, choice. Did you mean `concept`?", text)
        self.assertTrue(text.endswith("\n1 problem\n"), text)
        self.assertEqual(run("check", "questions", folder=course)[0], 0)
        self.assertIn("Did you mean `knowledge`?", run("check", "knowlege", folder=course)[1])
        self.assertIn("run `check`", run("status", folder=course)[1])

    def test_several_courses(self):
        code, text = run("check", folder=HERE / "courses")
        self.assertNotEqual(code, 0)
        self.assertIn("--course", text)
        self.assertEqual(run("check", "--course", "el-corazon", folder=HERE / "courses")[0], 0)
        self.assertIn("\nS01 corazon.pptx", run("outline", "el-corazon", folder=HERE / "courses")[1], "the name alone is enough")
        code, text = run("outline", "el-corason", folder=HERE / "courses")
        self.assertEqual(code, 2)
        self.assertIn("not known: el-corason", text)

    def test_questions_for_the_student(self):
        """The student does not know S03, so `status` does not say it."""
        text = run("status", folder=HERE / "courses/money-basics")[1]
        self.assertIn("  ask    whiteboard.jpg: not readable: the corner", text)
        self.assertNotRegex(text, r"\bS\d\d\b")


class Setup(Folder):
    def test_types(self):
        self.put("a.txt")
        self.put("b.zip")
        code, text = run("setup", self.folder)
        self.assertEqual(code, 0, "text files need nothing")
        self.assertIn("1 file .zip: not a type that the skill reads", text)
        self.assertNotIn("pip install", text)
        self.assertNotEqual(run("setup", self.folder / "gone")[0], 0)

    def test_every_type_has_a_line(self):
        lines, missing, unread = look({t: 1 for t in TYPES})
        text = "\n".join(lines)
        for name in ("Python", "pypdfium2", "Pillow", "openpyxl", "PowerPoint", "Excel", "Word"):
            self.assertIn(name, text)

    def test_a_missing_package_is_for_the_student(self):
        self.put("a.pdf")
        done = subprocess.run([sys.executable, "-S", "-X", "utf8", str(SCRIPTS / "mastery.py"), "setup", str(self.folder)],   # -S: Python without packages
                              capture_output=True, text=True, encoding="utf-8")
        text = done.stdout
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("Missing Python packages: pypdfium2 Pillow. Do not install them.", text)
        self.assertIn("#python-packages", text)
        self.assertIn(sys.executable, text)
        self.assertIn("### Python packages", (HERE.parent / "README.md").read_text("utf-8"), "the link goes there")

    def test_no_file_installs_a_package(self):
        """The plugin does not install, and does not tell Claude to install."""
        plugin = HERE.parent / "plugin"
        files = [p for p in plugin.rglob("*") if p.suffix in (".py", ".md", ".json", ".js", ".html")]
        self.assertGreater(len(files), 30)
        for path in files:
            self.assertNotRegex(path.read_text("utf-8"), r"(?i)\bpip3?\b|\bnpm i(nstall)?\b|\bnpx\b|\buvx?\b|ensurepip", str(path))

    def test_nothing_is_installed(self):
        code = (SCRIPTS / "parts/setup.py").read_text("utf-8") + (SCRIPTS / "mastery.py").read_text("utf-8")
        self.assertNotIn("subprocess", code)


class Skill(unittest.TestCase):
    CODE = sorted([*SCRIPTS.rglob("*.py"), *HERE.glob("*.py")])

    def test_old_python(self):
        for path in self.CODE:
            ast.parse(path.read_text("utf-8"), str(path), feature_version=(3, 10))

    def test_only_what_python_brings(self):
        """The base needs no package. Only `extract` uses some, inside a function, so everything else works without them."""
        ours = {"parts", "students", *(p.stem for p in self.CODE)}
        packages = {"sources.py": {"pypdfium2", "PIL", "openpyxl"}, "pictures.py": {"pypdfium2", "PIL"}, "office.py": {"win32com"},
                    "small.py": {"PIL"}, "test_extract.py": {"PIL", "openpyxl"}, "test_office.py": {"win32com"}}
        for path in self.CODE:
            tree = ast.parse(path.read_text("utf-8"))
            for x in ast.walk(tree):
                names = [a.name for a in x.names] if isinstance(x, ast.Import) else [x.module or ""] if isinstance(x, ast.ImportFrom) and not x.level else []
                for name in names:
                    allowed = sys.stdlib_module_names | ours | (set() if x in tree.body else packages.get(path.name, set()))
                    self.assertTrue(name.split(".")[0] in allowed, f"{path.name}: {name}")

    def test_skill_file(self):
        text = (SKILL / "SKILL.md").read_text("utf-8")
        top = text.split("---")[1]
        self.assertTrue(text.isascii(), "SKILL.md: letters without accents only")
        self.assertIn("name: from-zero-to-hero", top)
        about = " ".join(re.search(r"description: >-\n((?:  .*\n)+)", top)[1].split())
        self.assertTrue(200 < len(about) <= 1024, len(about))
        self.assertLess(text.count("\n"), 500)
        for name in re.findall(r"\]\(([^)#]+)\)", text):
            self.assertTrue((SKILL / name).exists(), f"SKILL.md names {name}, and it does not exist")


if __name__ == "__main__":
    unittest.main()
