"""Orbit Maths -- the exact checker. A sheet's answer is worked out twice: the literal written on the sheet (worked by hand) and `solve`, which
evaluates the sheet's formula with exact fractions and units. The tests insist they agree. Judging a player's answer is exact where the answer is a
terminating number at the sheet's decimal places, and within half a unit of the last place where it is not (and the sheet says to round). No floats,
no clock, no randomness."""

import ast
import re
from fractions import Fraction

import units

MAX_TEXT = 40
_OPS = {ast.Add: "__add__", ast.Sub: "__sub__", ast.Mult: "__mul__", ast.Div: "__truediv__"}


class BadExpr(ValueError):
    pass


def _walk(node, env):
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return getattr(_walk(node.left, env), _OPS[type(node.op)])(_walk(node.right, env))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        inner = _walk(node.operand, env)
        return -inner if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return units.Q(Fraction(str(node.value)))
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "table" and not node.keywords:
        args = [_walk(a, env) for a in node.args]
        if len(args) < 3 or len(args) % 2 == 0:
            raise BadExpr("table(x, key, value, ...)")
        x, rest = args[0], args[1:]
        for key, value in zip(rest[::2], rest[1::2]):
            x._same(key)
            if x.value == key.value:
                return value
        raise BadExpr("no table row matches")
    raise BadExpr("not arithmetic: " + ast.dump(node))


def evaluate(expr, env):
    """`expr` over the quantities in `env`. -> a units.Q."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as err:
        raise BadExpr(str(err))
    return _walk(tree.body, env)


def names(expr):
    """The given keys a formula reads (not the function name `table`)."""
    return {n.id for n in ast.walk(ast.parse(expr, mode="eval")) if isinstance(n, ast.Name) and n.id != "table"}


def environment(givens, override=None):
    """key -> quantity, from (key, label, value, unit) givens. `override` swaps a value (used by the dependency test)."""
    out = {}
    for key, _label, value, unit in givens:
        out[key] = units.quantity((override or {}).get(key, value), unit)
    return out


def solve_expr(expr, givens, unit, override=None):
    """The exact answer in `unit`, raising units.UnitError when the dimensions do not match the unit asked for."""
    result = evaluate(expr, environment(givens, override))
    if result.dim != units.dims(unit):
        raise units.UnitError("answer has dimension %s, unit %r needs %s" % (result.dim, unit, units.dims(unit)))
    return result.value / units.scale(unit)


def rounded(value, places):
    """Round half up (away from zero) to `places` decimals, exactly."""
    factor = 10 ** places
    scaled = abs(value) * factor
    whole = int(scaled + Fraction(1, 2))
    return Fraction(whole if value >= 0 else -whole, factor)


def terminates(value, places):
    return rounded(value, places) == value


def text_of(value, places):
    """A number as the sheet writes it, with no trailing zeros ('1.5', '45', '1 000' stays '1000')."""
    r = rounded(value, places)
    sign = "-" if r < 0 else ""
    r = abs(r)
    factor = 10 ** places
    whole, frac = divmod(int(r * factor), factor)
    out = str(whole)
    if places and frac:
        out += "." + str(frac).zfill(places).rstrip("0")
    return sign + out


_PLAIN = re.compile(r"^-?(\d+(\.\d*)?|\.\d+)$")
_GROUPED = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d*)?$")


def parse_answer(text):
    """-> (Fraction or None, a message saying why not). Spaces and thousands commas are fine; a decimal comma is not guessed at."""
    if not isinstance(text, str):
        return None, "Type a number."
    t = text.strip().replace("\u2212", "-").replace(" ", "")
    if not t:
        return None, "Type or dial a number first."
    if len(t) > MAX_TEXT:
        return None, "That number is far too long."
    if _GROUPED.match(t):
        t = t.replace(",", "")
    if not _PLAIN.match(t):
        return None, "Use digits and a point for decimals, for example 1.5."
    return Fraction(t), ""


def judge_number(exact, places, text):
    """-> (kind, message) where kind is 'right', 'wrong' or 'unread' (not a number: nothing is counted)."""
    value, why = parse_answer(text)
    if value is None:
        return "unread", why
    if terminates(exact, places):
        return ("right" if value == exact else "wrong"), ""
    ok = abs(value - exact) <= Fraction(1, 2 * 10 ** places)
    return ("right" if ok else "wrong"), ""
