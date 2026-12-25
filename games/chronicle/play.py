"""Chronicle -- side exercises built only from what the player has already learned.

Logic grid: deduce the order of five moments from clues taken from the date claims.
Glitch hunt: a few date claims where one year has been changed on purpose, clearly labelled as an exercise; the player
finds it against the sources. Nothing here changes the archive, and every solve counts in the practice ledger.
Exercise boards live only in memory; the ledger is what is saved."""

from itertools import permutations

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog
from puzzle import Rng, fnv1a64
from setdata import event_key, year_of

ACTIONS = {}
READERS = {}


def _learned(cset):
    """Learned moments in the set's fixed order."""
    learned = _prog(cset.id)["learned"]
    return [e for e in cset.event_order if e in learned]


def _board(kind, cset=None):
    board = S["boards"].get(kind)
    cset = cset or _cur_set()
    return board if board and cset and board["set"] == cset.id else None


def _open(kind):
    board = _board(kind)
    if board is None or board["status"] != "playing":
        raise _Bad("Start a new one first.")
    return board, SETS[board["set"]]


def _turn(kind):
    """A new number for each board started, so a fresh one differs from the last."""
    S["turns"][kind] = S["turns"].get(kind, -1) + 1
    return S["turns"][kind]


def _rng(kind, cset, turn):
    return Rng("chronicle-%s|%s|%s|%d" % (kind, cset.id, cset.version, turn + progress.count(kind)))


def _code(cset, *parts):
    return "%s:%x" % (cset.id, fnv1a64("|".join(str(p) for p in parts)))


# ---- glitch hunt: one planted wrong year ----------------------------------------------------------------------------

DRILL_LINES = 4
DRILL_MIN = 3


def _act_drill_start(_req):
    cset = _cur_set()
    pool = [e for e in _learned(cset) if str(year_of(cset.events[e])) in cset.date_claim(e)["text"]] if cset else []
    if len(pool) < DRILL_MIN:
        raise _Bad("Find at least three moments first: the passage is built from them.")
    rng = _rng("drill", cset, _turn("drill"))
    lines = rng.sample(pool, min(DRILL_LINES, len(pool)))
    planted = lines[rng.below(len(lines))]
    year = year_of(cset.events[planted])
    used = " ".join(cset.date_claim(e)["text"] for e in lines)
    wrong = [y for y in range(year - 9, year + 10) if abs(y - year) >= 2 and str(y) not in used]
    S["boards"]["drill"] = {"set": cset.id, "lines": lines, "planted": planted, "wrong": rng.shuffle(wrong)[0],
                            "tried": [], "status": "playing"}
    return True


def _act_drill_pick(req):
    board, cset = _open("drill")
    line = req.get("line")
    if type(line) is not int or not 0 <= line < len(board["lines"]):
        raise _Bad("Pick one of the sentences.")
    if board["lines"][line] != board["planted"]:
        if line not in board["tried"]:
            board["tried"].append(line)
        return True
    board["status"] = "solved"
    progress.record("drill", _code(cset, board["planted"], board["wrong"], *sorted(board["lines"])))
    return True


def _drill_view(cset):
    board = _board("drill", cset)
    out = {"can_start": len(_learned(cset)) >= DRILL_MIN, "count": progress.count("drill"), "lines": None}
    if board is None:
        return out
    year = year_of(cset.events[board["planted"]])
    lines = []
    for n, event_id in enumerate(board["lines"]):
        claim = cset.date_claim(event_id)
        text = claim["text"]
        if event_id == board["planted"]:
            text = text.replace(str(year), str(board["wrong"]))
        lines.append({"n": n, "text": text, "checked": n in board["tried"], "sources": cset.resolved_sources(claim)})
    out.update(lines=lines, status=board["status"])
    if board["status"] == "solved":
        out["answer"] = {"n": board["lines"].index(board["planted"]), "wrong": board["wrong"], "year": year,
                         "text": cset.date_claim(board["planted"])["text"]}
    return out


# ---- logic grid: deduce the order of five moments from clues -----------------------------------------------------------

SIZE = 5
PLACES = ("first", "second", "third", "fourth", "fifth")


def _distinct_pool(cset):
    """Learned moments with different dates."""
    seen, out = set(), []
    for event_id in _learned(cset):
        key = event_key(cset.events[event_id])
        if key not in seen:
            seen.add(key)
            out.append(event_id)
    return out


def _clue(cset, kind, a, b, n):
    ta = "\u201c%s\u201d" % cset.events[a]["title"]
    tb = "\u201c%s\u201d" % cset.events[b]["title"] if b else ""
    if kind == "before":
        return "%s happened before %s." % (ta, tb)
    if kind == "gap":
        return "%s happened more than %d years before %s." % (ta, n, tb)
    if kind == "near":
        return "%s and %s happened within %d years of each other." % (ta, tb, n)
    if kind == "next":
        return "%s came directly before %s in this list of five." % (ta, tb)
    return "%s was not %s of the five." % (ta, PLACES[n])


def holds(clue, order, years):
    """Whether a clue is true of an order (event ids, first to last)."""
    kind, a, b, n = clue
    i = order.index(a)
    if kind == "not":
        return i != n
    j = order.index(b)
    if kind == "before":
        return i < j
    if kind == "next":
        return j == i + 1
    if kind == "gap":
        return i < j and years[b] - years[a] > n
    return abs(years[a] - years[b]) <= n


def _true_clues(cset, answer, years):
    """Every true clue. The year clues are about the real years, so an order is tested with the same years."""
    out = []
    for i, a in enumerate(answer):
        out += [("not", a, None, p) for p in range(SIZE) if p != i]
        for j, b in enumerate(answer):
            if i == j:
                continue
            apart = abs(years[b] - years[a])
            if i < j:
                out.append(("before", a, b, 0))
                if apart > 10:
                    out.append(("gap", a, b, (apart - 1) // 10 * 10))
                if j == i + 1:
                    out.append(("next", a, b, 0))
                if 0 < apart <= 50:
                    out.append(("near", a, b, (apart + 9) // 10 * 10))
    return out


def solutions(clues, events, years):
    return [list(o) for o in permutations(events) if all(holds(c, o, years) for c in clues)]


def make_logic(cset, pool, rng):
    """(answer, clues): five moments and a set of clues with exactly that one order, none of them spare."""
    events = rng.sample(pool, SIZE)
    answer = sorted(events, key=lambda e: event_key(cset.events[e]))
    years = {e: year_of(cset.events[e]) for e in events}
    chosen, left = [], solutions([], events, years)
    for clue in rng.shuffle(_true_clues(cset, answer, years)):
        keep = [o for o in left if holds(clue, o, years)]
        if len(keep) < len(left):
            chosen.append(clue)
            left = keep
        if len(left) == 1:
            break
    for clue in list(chosen):
        rest = [c for c in chosen if c is not clue]
        if len(solutions(rest, events, years)) == 1:
            chosen = rest
    return answer, chosen


def _act_logic_start(_req):
    cset = _cur_set()
    pool = _distinct_pool(cset) if cset else []
    if len(pool) < SIZE:
        raise _Bad("Find five moments first: the grid is built from them.")
    rng = _rng("logic", cset, _turn("logic"))
    answer, clues = make_logic(cset, pool, rng)
    S["boards"]["logic"] = {"set": cset.id, "answer": answer, "shown": rng.shuffle(answer), "clues": clues,
                            "status": "playing", "message": ""}
    return True


def _act_logic_check(req):
    board, cset = _open("logic")
    order = req.get("order")
    if not isinstance(order, list) or len(order) != SIZE or set(map(str, order)) != set(board["answer"]):
        raise _Bad("Tick one place for every moment, each place once.")
    right = sum(1 for a, b in zip(order, board["answer"]) if a == b)
    if right < SIZE:
        board["message"] = "%d of 5 are in the right place. Read the clues again; nothing is lost." % right
        return True
    board["status"], board["message"] = "solved", "Solved: that is the only order the clues allow."
    progress.record("logic", _code(cset, *board["answer"]))
    return True


def _logic_view(cset):
    board = _board("logic", cset)
    out = {"can_start": len(_distinct_pool(cset)) >= SIZE, "count": progress.count("logic"), "events": None}
    if board is None:
        return out
    out.update(events=[{"id": e, "letter": "ABCDE"[n], "title": cset.events[e]["title"]}
                       for n, e in enumerate(board["shown"])],
               clues=[_clue(cset, *c) for c in board["clues"]], status=board["status"], message=board["message"],
               code=_code(cset, *board["answer"]))
    if board["status"] == "solved":
        out["answer"] = [{"title": cset.events[e]["title"], "text": cset.date_claim(e)["text"],
                          "sources": cset.resolved_sources(cset.date_claim(e))} for e in board["answer"]]
    return out


ACTIONS.update({"logic_start": _act_logic_start, "logic_check": _act_logic_check})
ACTIONS.update({"drill_start": _act_drill_start, "drill_pick": _act_drill_pick})


def view(cset):
    return {"drill": _drill_view(cset), "logic": _logic_view(cset)}


def saved():
    return {}


def merge(_data):
    pass
