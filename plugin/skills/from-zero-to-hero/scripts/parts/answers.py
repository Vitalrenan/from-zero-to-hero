"""When is a typed answer right? tests/cases.json has the examples."""
import re

from .files import plain


def word(text):
    """'Fotossíntese.' = 'fotossintese'"""
    return re.sub(r"[\W_]+", " ", plain(text)).strip()


def numbers(text):
    """'1.331,00' and '1,331.00' can both be 1331. All values that this text can mean."""
    found, out = re.search(r"[-−]?\d(?:[\d.,\s]*\d)?", text), set()
    if not found:
        return out
    s = re.sub(r"\s", "", found[0]).replace("−", "-")
    for thousand, decimal in ((",", "."), (".", ",")):
        t, d = re.escape(thousand), re.escape(decimal)
        if re.fullmatch(rf"-?(\d{{1,3}}({t}\d{{3}})+|\d+)({d}\d+)?", s):
            out.add(float(s.replace(thousand, "").replace(decimal, ".")))
    return out


def typed(q, text):
    """The student wrote a word or a number."""
    if q["type"] == "word":
        return bool(word(text)) and word(text) in {word(x) for x in q["answers"]}
    return any(abs(a - b) <= q["near"] + 1e-9 for a in numbers(text) for x in q["answers"] for b in numbers(x))
