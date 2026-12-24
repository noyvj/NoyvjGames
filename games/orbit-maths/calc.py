"""Orbit Maths -- the calculator panel on every sheet (owner decision 2026-10-12: every sheet). Exact arithmetic over digits, a point, brackets and
+ - x / only, so it can never run anything else. No floats, no clock."""

import re
from fractions import Fraction

import check

MAX_LEN = 60
_SAFE = re.compile(r"^[0-9.+\-*/() ]*$")
PLACES = 6


def calculate(text):
    """-> (result string or "", message). Signs typed as x and / are turned into * and /."""
    if not isinstance(text, str):
        return "", "Type a sum first."
    t = text.replace("\u00d7", "*").replace("x", "*").replace("\u00f7", "/").replace("\u2212", "-").replace(",", "")
    if not t.strip():
        return "", "Type a sum first."
    if len(t) > MAX_LEN:
        return "", "That sum is too long for this little calculator."
    if not _SAFE.match(t) or "**" in t or "//" in t:
        return "", "Only numbers, brackets and + - x / work here."
    # a number written with leading zeros ("007") is not valid Python, so tidy it first
    t = re.sub(r"(?<![\d.])0+(?=\d)", "", t)
    try:
        value = check.evaluate(t.strip(), {}).value
    except ZeroDivisionError:
        return "", "Nothing can be divided by zero."
    except (check.BadExpr, ValueError, RecursionError):
        return "", "That sum is not finished yet."
    if abs(value) >= Fraction(10) ** 15:
        return "", "That number is bigger than this calculator can show."
    out = check.text_of(value, PLACES)
    if not check.terminates(value, PLACES):
        return out, "Shown to %d decimal places." % PLACES
    return out, ""
