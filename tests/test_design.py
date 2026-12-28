"""The design system: its rules (dev/design.md) in assets/style.css, and the page that shows it."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "plugin/skills/from-zero-to-hero"
STYLE = (SKILL / "assets" / "style.css").read_text("utf-8")
LIGHT, DARK = [dict(re.findall(r"(--[\w-]+): ([^;]+);", x)) for x in re.findall(r"^:root(?:\[data-theme=\"dark\"\])? \{\n(.*?)^\}", STYLE, re.S | re.M)]


class Rules(unittest.TestCase):
    def test_every_colour_has_a_dark_one(self):
        self.assertGreater(len(LIGHT), 50)
        self.assertEqual([k for k, v in LIGHT.items() if v.startswith("#") and k not in DARK], [])
        self.assertEqual([k for k in DARK if k not in LIGHT], [])

    def test_no_colour_outside_the_values(self):
        """A colour in a rule would stay the same in the dark theme. #000 is only the form of a mask."""
        rules = re.sub(r"^:root.*?^\}", "", STYLE, flags=re.S | re.M)
        self.assertEqual([x for x in re.findall(r"#[0-9a-f]{3,8}\b", rules, re.I) if x != "#000"], [])
        self.assertEqual(re.findall(r"#[0-9a-f]{6}\b", (SKILL / "assets" / "scene.js").read_text("utf-8"), re.I), [])

    def test_nothing_is_left_over(self):
        code = STYLE + "".join(p.read_text("utf-8") for p in (SKILL / "assets").glob("*.js")) + (SKILL / "scripts" / "parts" / "draw.py").read_text("utf-8")
        used = set(re.findall(r"var\((--[\w-]+)", code))
        self.assertEqual([k for k in LIGHT if k not in used], [], "a value that nothing uses")


class Page(unittest.TestCase):
    def test_it_can_be_made(self):
        with tempfile.TemporaryDirectory() as home:
            to = Path(home) / "design.html"
            done = subprocess.run([sys.executable, "-X", "utf8", str(REPO / "dev" / "design" / "make.py"), str(to)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(done.returncode, 0, done.stderr)
            text = to.read_text("utf-8")
        self.assertIn(STYLE, text)
        self.assertEqual(re.findall(r"/\*(?:STYLE|SCRIPT|DATA)\*/|<!--ICONS-->", text), [])
        self.assertEqual(re.findall(r'url\("(?!data:)|<(?:script|link)\b[^>]+(?:src|href)=', text), [], "it needs no other file")

    def test_its_own_style_stays_on_it(self):
        """The real pages stand in frames on this page. A rule for `.row` or `code` would change them, too."""
        own = re.sub(r"/\*.*?\*/", "", re.search(r"/\*STYLE\*/(.*?)</style>", (REPO / "dev" / "design" / "page.html").read_text("utf-8"), re.S)[1], flags=re.S)
        rules = [x.strip() for line in re.findall(r"([^{}]+)\{[^{}]*\}", re.sub(r"@container[^{]+\{", "", own)) for x in line.split(",")]
        self.assertGreater(len(rules), 60)
        self.assertEqual([x for x in rules if not re.match(r"\.ds-|#page > ", x)], [])


if __name__ == "__main__":
    unittest.main()
