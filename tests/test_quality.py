"""The questions: what the checks find when you see all of them together, and the second look without the solutions."""
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "plugin/skills/from-zero-to-hero" / "scripts")]
from parts import answers, blind, files, limits, quality                         # noqa: E402
import test_files                                                           # noqa: E402
from test_files import COURSES, MONEY                                       # noqa: E402

M01, COMPARE = "5-questions/M01.txt", "4-knowledge/compare.txt"
LONG = "+ 100 which is exactly five percent of two thousand every single year"

MISTAKES = [  # old text, new text, part of the message, a text on the line of the message
    ("? You lend 2,000 at 5% simple interest a year.", "? " + "You lend 2,000 at 5% simple interest a year. " * 8, "50 is the limit for medium", "id: simple-interest-m1 "),
    ("+ 100\n- self | 400\n- percentage | 10\n", LONG + " and it never changes at all in any year\n- self | 400\n- percentage | 10\n", "16 is the limit", "id: simple-interest-m1 "),
    ("+ 100\n- self | 400\n- percentage | 10\n", LONG + "\n- self | 400\n- percentage | 10\n", "much longer than the others", "id: simple-interest-m1 "),
    ("- self | 400\n- percentage | 10\n", "- self | All of the above\n- percentage | 10\n", "Write a real confusion", "id: simple-interest-m1 "),
    ("kts: compound-interest, simple-interest, period\n", "", "it mixes 2 to 4 KTs", "id: compound-interest-h2 "),
    ("kts: compound-interest, simple-interest, period\n", "kts: compound-interest, simple-interest\n", "names `period`, and this KT is not in `kts:`", "id: compound-interest-h2 "),
    ("kts: compound-interest, simple-interest, period\n", "kts: compound-interest, simple-interest, period, inflation\n", "comes in a later module", "id: compound-interest-h2 "),
    ("all four years.\ncalc: 2000 * 5 / 100 = 100", "all four years.\ncalc: 2000 * 5 / 1000 = 10", "neither the answer nor the feedback says it", "id: simple-interest-m1 "),
    ("! 5% of 2,000 is 100, in every year.", "! 5% of 2,000 is 100, as Bernoulli wrote in 1683.", "`Bernoulli`, `1683` is not in the files", "id: simple-interest-m1 "),
    ("? You lend 2,000 at 5%", "? You lend 2,000 to Marta at 5%", "`Marta` is not in the files", "id: simple-interest-m1 "),
    ("! No interest stays in the account.", "! No interest stays in the account. " + "It is taken out again. " * 8, "40 is the limit: 1 or 2 short", "id: compound-interest-h2 "),
    ("id: simple-interest-e2 | easy | understand", "id: simple-interest-m9 | medium | apply", "has 1 easy, 5 medium, 3 hard. It needs 2 easy, 4 medium, 3 hard", "id: simple-interest-e1 "),
    ("scene: neutral\nexam: yes\n? An account pays 30", "scene: neutral\n? An account pays 30", "has 1 hard with `exam: yes`. It needs 1 medium, 1 hard", "id: simple-interest-e1 "),
    ("scene: cooking\n? A restaurant borrows", "scene: baking\n? A restaurant borrows", "`baking` is no answer in profile.json", "id: simple-interest-e1 "),
    ("scene: cooking\n? A restaurant borrows", "scene: cokking\n? A restaurant borrows", "Did you mean `cooking`?", "id: simple-interest-e1 "),
    ("id: compound-interest-e1 | easy | understand | S01-p12\n", "id: compound-interest-e1 | easy | understand | S01-p12\nexam: yes\n", "is only for exams. Between the pages", None),
]


class Checks(test_files.Folder):
    def found(self, folder, file=M01):
        c = files.Course(folder)
        self.assertEqual(c.problems, [], "the readers find nothing here")
        return [p for p in quality.problems(c)]

    def test_every_mistake(self):
        folder = self.copy()
        path = folder / M01
        good = path.read_text("utf-8")
        self.assertEqual(self.found(folder), [])
        for old, new, message, line in MISTAKES:
            with self.subTest(new=new[:60], message=message):
                self.assertIn(old, good, "the test is old")
                text = good.replace(old, new, 1)
                path.write_text(text, "utf-8", newline="")
                found = self.found(folder)
                hits = [p for p in found if message in p.text]
                self.assertTrue(hits, f"expected `{message}`, got:\n" + "\n".join(p.text for p in found))
                if line:
                    line = line if line in text else line.replace("-e1 ", "-m9 ")
                    self.assertIn(line, text.split("\n")[hits[0].line - 1])

    def test_all_together(self):
        """Habits and missing things: they show only in the whole file."""
        folder = self.copy()
        path = folder / M01
        good = path.read_text("utf-8")
        blocks = re.split(r"\n(?=id: )", good)

        def texts(text):
            path.write_text(text, "utf-8", newline="")
            return " ".join(p.text for p in self.found(folder))

        longer = "\n".join(re.sub(r"^\+ (.*)$", lambda m: "+ " + m[1] + ", and this is how it always works", b, flags=re.M) if "\ntype:" not in b else b for b in blocks)
        self.assertIn("the right option is the longest. Students learn that fast", texts(longer))
        self.assertIn("asks the same as `simple-interest-e1`", texts(good.replace(
            "? A team borrows 1,000 at 10% simple interest a year. Year 1 costs 100. How much does year 2\n  cost?",
            "? A restaurant borrows 1,000 for an oven, with simple interest. On which amount is the\n  interest calculated every year?")))
        (folder / "5-questions/exams.txt").unlink()
        self.assertIn("`simple-interest` has no question. It needs 2 easy, 4 medium, 3 hard", texts(
            re.sub(r"\n# simple-interest\n.*?(?=\n# )", "\n", good, flags=re.S)))
        scenes = re.sub(r"^scene: (?!neutral).*$", "scene: cooking", good, flags=re.M)
        self.assertIn("`cooking` has", texts(scenes))
        path.write_text(good, "utf-8", newline="")
        compare = folder / COMPARE
        compare.write_text(re.sub(r"simple-interest vs compound-interest.*?\n\n", "", compare.read_text("utf-8") + "\n\n", flags=re.S), "utf-8")
        self.assertIn("vs", " ".join(p.text for p in self.found(folder) if p.file == COMPARE))

    def test_amount(self):
        self.assertEqual([sum(quality.amount(n)[0].values()) for n in (1, 40, 41, 70, 71, 130, 131, 250, 251, 5000)], [9, 9, 7, 7, 5, 5, 4, 4, 3, 3])
        for n in (30, 60, 100):
            all_, exam = quality.amount(n)
            self.assertGreaterEqual(all_["medium"] + all_["hard"] - sum(exam.values()), 3, "the final check needs 3 different ones")

    def test_fewer_hard_ones_with_a_reason(self):
        folder = self.copy()
        path = folder / M01
        text = "\n".join(b for b in path.read_text("utf-8").split("\n\n") if not b.startswith(("id: simple-interest-h2", "id: simple-interest-h3"))).replace("\nid: ", "\n\nid: ")
        path.write_text(text, "utf-8", newline="")
        self.assertTrue(any("`simple-interest` has 2 easy, 4 medium, 1 hard" in p.text for p in self.found(folder)))
        path.write_text(text.replace("# simple-interest\n", "# simple-interest | few: the files connect it with nothing else\n"), "utf-8", newline="")
        self.assertEqual([p.text for p in self.found(folder)], [])
        path.write_text(text.replace("# simple-interest\n", "# simple-interest | few\n"), "utf-8", newline="")
        self.assertTrue(any("few: why" in p.text for p in files.Course(folder).problems))

    def test_the_own_kt_is_self(self):
        path = self.folder / "M01.txt"
        path.write_text("# a\nid: a-e1 | easy | remember | S01-p1\nscene: neutral\n? Which?\n+ x\n- a | y\n- b | z\n- self | w\n! Why.\n", "utf-8")
        problems = []
        q, = files.read_questions(path, problems)
        self.assertEqual((problems, [w["kt"] for w in q["wrong"]]), ([], ["self", "b", "self"]))

    def test_words_for_claude(self):
        folder = self.copy()
        path = folder / M01
        path.write_text(path.read_text("utf-8").replace("! Simple interest looks only", "! In an amortization simple interest looks only"), "utf-8", newline="")
        self.assertIn("amortization (simple-interest-e1)", " ".join(quality.look(files.Course(folder))))


    def test_words_of_the_pages(self):
        folder = self.copy()
        path = sorted((folder / "3-course").glob("M01*/C01*.md"))[0]
        self.assertNotIn("galaxies", " ".join(quality.look_pages(files.Course(folder))))
        path.write_text(path.read_text("utf-8").replace("\nidea: ", "\nidea: Seen from galaxies: ", 1), "utf-8", newline="")
        self.assertIn("galaxies (line ", " ".join(quality.look_pages(files.Course(folder))))


class Answers(unittest.TestCase):
    def test_typed(self):
        """The same cases are tested in the browser, too."""
        for case in json.loads((HERE / "cases.json").read_text("utf-8")):
            with self.subTest(**case):
                self.assertEqual(answers.typed({"type": case["type"], "answers": case["answers"], "near": case.get("near", 0)}, case["text"]), case["right"])


class Blind(unittest.TestCase):
    def test_a_perfect_student(self):
        for folder in sorted(COURSES.iterdir()):
            c = files.Course(folder)
            some = list(c.questions.values())
            lines = [f"{q['id']}: {q['answers'][0] if q['type'] in ('word', 'number') else blind.solution(q)}" for q in some]
            out, same, n = blind.compare(some, "\n".join(lines))
            self.assertEqual((out, same), ([], n))
            text = "\n".join(blind.sheet(c, some))
            for q in some:
                self.assertIn(q["id"] + ": ", text)
                self.assertFalse(f"! {q['why']}" in text or f"+ {q['right'][:1]}" in text)

    def test_the_sheet_says_nothing(self):
        """The right option stands on every place equally often, and an order is never right already."""
        some = [q for f in COURSES.iterdir() for q in files.Course(f).questions.values()]
        one = [blind.solution(q) for q in some if q["type"] == "one"]
        for letter in "abcd":
            self.assertTrue(.18 < one.count(letter) / len(one) < .32, (letter, one.count(letter), len(one)))
        self.assertTrue(all(blind.order(q) != q["order"] for q in some if q["type"] == "order"))

    def test_other_answers(self):
        c = files.Course(MONEY)
        q = c.questions["simple-interest-m1"]
        good = blind.solution(q)
        for text, same in ((good, 1), (f"**{good}**", 1), (f"{good})", 1), (good.upper(), 1), ("? both are right", 0), ("", 0), ("abcd".replace(good, "")[0], 0)):
            out, n, _ = blind.compare([q], f"- {q['id']}: {text}")
            self.assertEqual(n, same, text)
            self.assertEqual(len(out), 1 - same)
        self.assertIn("no answer", blind.compare([q], "")[0][0])

    def test_a_hard_question_needs_a_proof(self):
        """What is only in the head of the writer is invented, also when it is true."""
        c = files.Course(MONEY)
        q, pages = c.questions["simple-interest-h1"], {w: x["title"] + " " + x["text"] for w, x in c.raw.items()}
        for said, message in (('| "Interest is always calculated on the starting amount"', None), ("| **every period** brings the same interest + 1,000 at 10% a year", None),
                              ("", "no proof"), ("| interest", "no proof"), ("| the bank keeps the salt in the sea", "is not on its pages"),
                              ("| Interest is always calculated on the starting amount + everybody knows the rest", "is not on its pages")):
            out, same, _ = blind.compare([q], f"{q['id']}: {blind.solution(q)} {said}", pages)
            self.assertEqual(same, 1, said)
            self.assertTrue(message in out[0] if message else not out, (said, out))
        self.assertIn("need a proof", "\n".join(blind.sheet(c, [q])))


PROFILE = {"career": ["business owner"], "hobbies": [{"name": "cooking", "level": "deep"}], "lives": ["Lima, Peru"], "dream": ["Kyoto, Japan"], "theme": "cooking"}


class World(test_files.Folder):
    """One page and one question in 3 use the world of the student. Of 10 such questions: 5 career, 3 hobbies, 2 places."""
    CYCLE = ["business owner", "cooking", "business owner", "Lima, Peru", "business owner", "cooking", "business owner", "Kyoto, Japan", "business owner", "cooking"]

    def course(self, every=3, cycle=CYCLE, pages=3, profile=PROFILE):
        """The sample course with a new profile. Every 3rd question and page gets a scene."""
        folder, n, k = self.copy(), 0, 0
        (folder / "profile.json").write_text(json.dumps(profile), "utf-8")
        journey = folder / "3-course/journey.md"
        journey.write_text(re.sub(r"^theme: [^|]+", "theme: cooking ", journey.read_text("utf-8")), "utf-8")
        for path in sorted((folder / "5-questions").glob("M*.txt")):
            def scene(_):
                nonlocal n, k
                hit = (n + n // 9) % every == 0                             # 9 questions for every KT: not always the same ones, like those for exams
                n, k = n + 1, k + hit
                return f"scene: {cycle[k % len(cycle)]}" if hit else "scene: neutral"
            path.write_text(re.sub(r"^scene: [^|\n]*[^|\s]", scene, path.read_text("utf-8"), flags=re.M), "utf-8")
        for path in (folder / "3-course").glob("M*/*.md"):
            page, out = -1, []
            for line in path.read_text("utf-8").split("\n"):
                page += line.startswith("## ")
                if not line.startswith(("world:", "differs:")):
                    out.append(line)
                    if line.startswith("idea:") and page % pages == 0:
                        out.append("world: cooking | A restaurant saves money for an oven.")
            path.write_text("\n".join(out), "utf-8")
        return files.Course(folder)

    def found(self, **how):
        c = self.course(**how)
        self.assertEqual(c.problems, [])
        return " / ".join(p.text for p in limits.problems(c) if re.search("scene|world:|% use", p.text))

    def test_one_in_three_is_right(self):
        c = self.course()
        self.assertEqual(self.found(), "")
        self.assertRegex(quality.look(c)[0], r"Scenes: 75 of 225 questions \(33%.*career \d+ \(50%.*hobbies \d+ \(30%.*places \d+ \(20%")

    def test_too_many_questions(self):
        self.assertIn("questions have a scene. One in 3 is right", self.found(every=2))

    def test_the_wrong_world(self):
        self.assertIn("100% use hobbies (about 30% is right)", self.found(cycle=["cooking"]))

    def test_a_missing_answer(self):
        some = {k: v for k, v in PROFILE.items() if k not in ("lives", "dream")}
        self.assertEqual({k: round(v, 3) for k, v in quality.shares(some).items()}, {"career": .625, "hobbies": .375})
        self.assertEqual(self.found(profile=some, cycle=["business owner", "cooking", "business owner"]), "")
        self.assertEqual(quality.shares({}), {})

    def test_too_many_pages(self):
        self.assertIn("pages have `world:`", self.found(pages=1))

    def test_two_pages_side_by_side(self):
        c = self.course(pages=99)
        x = next(x for x in c.classes.values() if sum(len(ch["topics"]) for ch in x["chapters"]) >= 4)
        t = [t for ch in x["chapters"] for t in ch["topics"]][1]
        t["world"], t["at"]["world"] = {"name": "cooking", "text": "A restaurant saves."}, t["line"]
        self.assertTrue(any("side by side" in p.text for p in limits.problems(c)))

    def test_the_example_in_the_rules(self):
        text = (HERE.parent / "plugin/skills/from-zero-to-hero" / "references/first-conversation.md").read_text("utf-8")
        path, found = self.folder / "profile.json", []
        path.write_text(re.search(r"```json\n(.+?)```", text, re.S)[1], "utf-8")
        self.assertEqual(files.answers(files.read_profile(path, found)), {"nurse": "career", "cooking": "hobbies", "travelling": "hobbies", "Lima, Peru": "places", "Kyoto, Japan": "places"})
        path.write_text(json.dumps({**PROFILE, "career": ["a", "b"], "lives": [{"name": "Lima"}]}), "utf-8")
        files.read_profile(path, found)
        self.assertEqual([re.search(r"Keep 1 at most|Lima, Peru", p.text)[0] for p in found], ["Keep 1 at most", "Lima, Peru"])

    def test_the_forms_fit_in_the_tool(self):
        """4 questions, headers of 12 letters, 2 to 4 options: more is not possible in a form."""
        text = (HERE.parent / "plugin/skills/from-zero-to-hero" / "references/first-conversation.md").read_text("utf-8")
        tables = [t for t in re.findall(r"(?:^\|.*\n)+", text, re.M) if t.startswith("| Header")]
        self.assertEqual([t.count("\n") - 2 for t in tables], [3, 3, 3, 3, 4, 4, 4])
        for t in tables:
            for row in t.strip().split("\n")[2:]:
                header, question, options = (x.strip() for x in row.strip("|").split("|"))
                self.assertLessEqual(len(header), 12)
                self.assertTrue(header in ("Material",) or 2 <= options.count(" · ") + 1 <= 4, row)


if __name__ == "__main__":
    unittest.main()
