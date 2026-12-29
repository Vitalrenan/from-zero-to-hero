"""Draws formulas: one line in, like people type it, and MathML out. Every browser can show MathML, so nothing has to be installed.

total = start * (1 + rate)^n        6 CO_2 + 6 H_2O -> C_6H_12O_6 + 6 O_2        x = (-b +- sqrt(b^2 - 4ac)) / (2a)
"""
import re
from html import escape

SIGNS = {"<=>": "⇔", "<->": "⇌", "->": "→", "=>": "⇒", "<=": "≤", ">=": "≥", "!=": "≠", "~=": "≈", "+-": "±", "*": "×", "-": "−", "...": "…", "'": "′"}
GREEK = dict(zip("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau phi chi psi omega".split(), "αβγδεζηθικλμνξπρστφχψω"))
GREEK |= {k.capitalize(): v for k, v in zip("gamma delta theta lambda xi pi sigma phi psi omega".split(), "ΓΔΘΛΞΠΣΦΨΩ")}
LARGE = {"sum": "∑", "prod": "∏", "int": "∫"}                               # their limits stand above and below
UPRIGHT = "sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh log ln lg exp lim max min mod sen tg".split()
WORDS = {"inf": "∞", "infinity": "∞", "grad": "∇", "partial": "∂", "in": "∈", "notin": "∉", "cup": "∪", "cap": "∩", "subset": "⊂", "forall": "∀", "exists": "∃"}
OVER = {"vec": "→", "bar": "¯", "hat": "^", "dot": "˙"}
BEFORE = ("Delta", "partial", "grad")                                       # they belong to the next letter: Delta t
ATOMS = r"(?:[A-Z][a-z]?)+"                                                 # H, Na, NaCl
OPEN, CLOSE = "([{", ")]}"
TOKEN = re.compile(r'"[^"]*"|\d+(?:[.,]\d+)*|[^\W\d_]+|<=>|<->|\.\.\.|->|=>|<=|>=|!=|~=|\+-|\S')


def tokens(text):
    return TOKEN.findall(re.sub(r"(?<=\d)[a-z]{2,3}(?![^\W\d_])", lambda m: " ".join(m[0]), text))     # 4ac = 4 a c, but 4 cm = 4 cm


class Reader:
    def __init__(self, text):
        self.all, self.i = tokens(text), 0
        if not self.all:
            raise ValueError("the formula is empty.")
        letters = [t for t in self.all if t[0].isalpha()]
        self.chemistry = "=" not in self.all and bool(letters) and all(re.fullmatch(ATOMS, t) for t in letters) and any(t in ("->", "<->", "_") for t in self.all)

    def now(self):
        return self.all[self.i] if self.i < len(self.all) else None

    def next(self):
        self.i += 1
        return self.all[self.i - 1]

    def row(self, end=None):
        """Everything up to the closing bracket."""
        out = []
        while (t := self.now()) != end:
            if t is None:
                raise ValueError(f"a bracket is open: `{end}` is missing.")
            if t in CLOSE:
                raise ValueError(f"`{t}` closes a bracket that is not open.")
            if t == "/":
                self.next()
                if not out or out[-1][0] == "sign":
                    raise ValueError("`/` needs something above and below: `a / b`.")
                out[-1] = ("atom", f"<mfrac>{plain(out[-1])}{plain(self.part())}</mfrac>")
            else:
                out.append(self.part())
        return out

    def part(self):
        """One thing with its ^ and _."""
        base = self.atom()
        up = down = None
        while self.now() in ("^", "_"):
            if self.next() == "^":
                up = plain(self.atom(small=True))
            else:
                down = plain(self.atom(small=True))
        if up is None and down is None:
            return base
        a, b = ("munder", "mover") if base[0] == "large" else ("msub", "msup")
        if up and down:
            return "atom", f"<{a}{b[1:]}>{base[1]}{down}{up}</{a}{b[1:]}>"
        return "atom", f"<{b}>{base[1]}{up}</{b}>" if up else f"<{a}>{base[1]}{down}</{a}>"

    def group(self, start):
        """A bracket grows with its row. In a row of its own, a fraction beside it does not make it taller."""
        end = CLOSE[OPEN.index(start)]
        inside = join(self.row(end))
        self.next()
        return "group", f'<mrow><mo stretchy="true">{start}</mo>{inside}<mo stretchy="true">{end}</mo></mrow>', inside

    def argument(self, word):
        if self.now() != "(":
            raise ValueError(f"`{word}` needs brackets: `{word}(x)`.")
        return plain(self.group(self.next()))

    def atom(self, small=False):
        """`small`: after ^ and _. There a sign can stand alone: Na^+"""
        t = self.now()
        if t is None or t in CLOSE:
            raise ValueError("something is missing at the end.")
        self.next()
        if t in OPEN:
            return self.group(t)
        if t[0] == '"':
            return "text", f"<mtext>{escape(t[1:-1])}</mtext>"
        if t[0].isdigit():
            if small and self.now() in ("+", "-") and self.i + 1 >= len(self.all) or small and self.now() in ("+", "-") and self.all[self.i + 1] in ("+", "->", "<->", "=", ")"):
                return "atom", f"<mrow><mn>{t}</mn><mo>{SIGNS.get(self.next(), '+')}</mo></mrow>"           # Ca^2+
            return "atom", f"<mn>{t}</mn>"
        if t == "sqrt":
            return "atom", f"<msqrt>{self.argument(t)}</msqrt>"
        if t == "root":
            n = self.argument(t)
            return "atom", f"<mroot>{self.argument(t)}{n}</mroot>"
        if t in OVER and self.now() == "(":
            return "atom", f'<mover accent="true">{self.argument(t)}<mo>{OVER[t]}</mo></mover>'
        if t == "abs" and self.now() == "(":
            return "atom", f"<mrow><mo>|</mo>{self.argument(t)}<mo>|</mo></mrow>"
        if t in LARGE:
            return "large", f"<mo>{LARGE[t]}</mo>"
        if t in ("lim", "max", "min"):
            return "large", f"<mo>{t}</mo>"
        if t in UPRIGHT:
            return "atom", f'<mi mathvariant="normal">{t}</mi>' + ("" if self.now() in ("(", "^", "_", None) else '<mspace width=".17em"/>')
        if t in BEFORE and self.now() and self.now()[0].isalpha():
            return "atom", f"<mrow><mi>{GREEK.get(t) or WORDS[t]}</mi>{plain(self.part())}</mrow>"
        if t in GREEK or t in WORDS:
            return ("atom" if t in GREEK else "sign"), f"<mi>{GREEK.get(t) or WORDS[t]}</mi>"
        if t[0].isalpha():
            if self.chemistry:
                return "atom", f"<mtext>{t}</mtext>"
            if len(t) == 1:
                return "atom", f"<mi>{t}</mi>"
            return "atom" if self.now() in ("^", "_") else "text", f"<mtext>{escape(t)}</mtext>"
        return "sign", f"<mo>{escape(SIGNS.get(t, t))}</mo>"


def plain(x):
    """One thing without its outer brackets: (a + b) / c does not need them."""
    return f"<mrow>{x[2] if x[0] == 'group' else x[1]}</mrow>"


def join(row):
    """Two words that stand side by side need a space: starting amount."""
    out = ""
    for i, x in enumerate(row):
        out += "<mspace width='.3em'/>" if i and x[0] == "text" and row[i - 1][0] == "text" else ""
        out += x[1]
    return out


def draw(text):
    """`a = b | c = d` -> two formulas, one below the other."""
    lines = [x.strip() for x in text.split("|")]
    return f'<div class="formula">{"".join(f"<math display={chr(34)}block{chr(34)}><mrow>{join(Reader(x).row())}</mrow></math>" for x in lines)}</div>'


def problem(text):
    try:
        draw(text)
    except ValueError as e:
        return str(e)
