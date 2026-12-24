"""Repair the Ship's Code: the checker. It runs every shown and hidden test of a level against a piece of code and says, in words, what happened."""

from run import call_once, error_info
from sandbox import SandboxError, load
from sandbox_limits import weigh


def same(got, expected):
    """Is the answer right? Whole numbers must be whole numbers and True must be True: 2.0 is not 2 here. A decimal target accepts any number that close."""
    if type(expected) is float:
        return type(got) in (int, float) and abs(got - expected) < 1e-9
    if type(got) is not type(expected):
        return False
    if type(expected) in (list, tuple):
        return len(got) == len(expected) and all(same(g, e) for g, e in zip(got, expected))
    if type(expected) is dict:
        return got.keys() == expected.keys() and all(same(got[k], v) for k, v in expected.items())
    return got == expected


def shown(value):
    """A value the way Python writes it, cut if long."""
    try:
        weigh(value)
        text = repr(value)
    except SandboxError:
        return "(a very large value)"
    return text if len(text) <= 120 else text[:117] + "..."


def call_words(name, args):
    return "%s(%s)" % (name, ", ".join(shown(a) for a in args))


def cases(level):
    """Every test of a level, the shown ones first."""
    return level["tests"]


def run_level(level, code, helpers=()):
    """{"error": info or None, "tests": [{ok, got, error, skipped}], "output": text}. `helpers` are syntax trees of the functions the level brings."""
    tests = []
    try:
        tree = load(code)
    except SandboxError as err:
        info = error_info(err, err.line)
        return {"error": info, "tests": [{"ok": False, "got": None, "error": None, "skipped": True} for _ in cases(level)], "output": ""}
    output = ""
    stopped = False
    for args, expected in cases(level):
        if stopped:
            tests.append({"ok": False, "got": None, "error": None, "skipped": True})
            continue
        value, error, printed = call_once(tree, helpers, level["func"], args)
        output = output or printed
        ok = error is None and same(value, expected)
        tests.append({"ok": ok, "got": None if error else shown(value), "error": error, "skipped": False})
        if error and error["kind"] in ("steps", "big"):
            stopped = True          # the same loop would only run out again; say it once
    return {"error": None, "tests": tests, "output": output}


def passes(result):
    return result["error"] is None and bool(result["tests"]) and all(t["ok"] for t in result["tests"])
