"""Query the Archive -- the checker. A query passes a slip when it returns the expected table on the archive AND on the backup copy: the same columns
(by position; when the column names are exactly the expected ones, in any order), the same rows, and the same order only when the slip asks for one.
The expected tables come from running the slip's own reference query, so data and answers can never disagree."""

import archive
import guard
import sqltext

_db = {}
_expected = {}
TOLERANCE = 0.005


def database(which):
    """The locked database (built once per load from fixed data)."""
    if which not in _db:
        _db[which] = guard.open_archive(which)
    return _db[which]


def expected(slip, which):
    key = (slip["id"], which)
    if key not in _expected:
        result = guard.run(database(which), slip["ref"])
        if not result["ok"]:
            raise AssertionError("reference query of %s failed: %s" % (slip["id"], result["message"]))
        _expected[key] = result
    return _expected[key]


def _same_cell(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < TOLERANCE
    return type(a) is type(b) and a == b


def _same_row(a, b):
    return len(a) == len(b) and all(_same_cell(x, y) for x, y in zip(a, b))


def _same_bag(mine, theirs):
    left = list(theirs)
    for row in mine:
        for i, other in enumerate(left):
            if _same_row(row, other):
                del left[i]
                break
        else:
            return False
    return not left


def _reorder(result, want):
    """Put the columns in the expected order when the names are exactly the expected ones, each once."""
    mine = [c.lower() for c in result["columns"]]
    theirs = [c.lower() for c in want["columns"]]
    if mine != theirs and len(set(theirs)) == len(theirs) and sorted(mine) == sorted(theirs):
        order = [mine.index(c) for c in theirs]
        return [[row[i] for i in order] for row in result["rows"]]
    return result["rows"]


def compare(result, want, ordered):
    """-> "" when the tables match, else the kind of difference: columns, fewer, more, values or order."""
    if len(result["columns"]) != len(want["columns"]):
        return "columns"
    rows = _reorder(result, want)
    if result["truncated"] or len(rows) > len(want["rows"]):
        return "more"
    if len(rows) < len(want["rows"]):
        return "fewer"
    if not _same_bag(rows, want["rows"]):
        return "values"
    if ordered and not all(_same_row(a, b) for a, b in zip(rows, want["rows"])):
        return "order"
    return ""


def words_for(kind, result, want):
    if kind == "columns":
        return "The slip asks for %d column%s (%s). Your table has %d." % (
            len(want["columns"]), "" if len(want["columns"]) == 1 else "s", ", ".join(want["columns"]), len(result["columns"]))
    return {"more": "Your table has too many rows. Something should be narrowing it.",
            "fewer": "Your table has too few rows. Something is leaving rows out.",
            "values": "The right number of rows, but some of the values differ.",
            "order": "The right rows, in the wrong order."}[kind]


def judge(slip, text):
    """Run a query for a slip. -> {"ran": False, ...guard's refusal} or {"ran": True, "passed", "kind", "why", "backup", "result"}."""
    result = guard.run(database(archive.REAL), text)
    if not result["ok"]:
        out = dict(result)
        out["ran"] = False
        return out
    want = expected(slip, archive.REAL)
    kind = compare(result, want, slip["ordered"])
    out = {"ran": True, "passed": False, "kind": kind, "why": "", "backup": "", "result": result}
    if kind:
        out["why"] = words_for(kind, result, want)
        return out
    spare = guard.run(database(archive.TWIN), text)
    twin_want = expected(slip, archive.TWIN)
    if not spare["ok"] or compare(spare, twin_want, slip["ordered"]):
        out["kind"] = "backup"
        out["why"] = ("It matches here, but not on the backup archive, which has the same tables with different rows. Ask the question rather than "
                      "naming particular rows or numbers.")
        out["backup"] = "Also checked on the backup archive: it did not match there."
        return out
    out["passed"] = True
    out["backup"] = "Also checked on the backup archive: it matches there too."
    return out


def tidy_length(slip):
    return sqltext.length(slip["ref"])
