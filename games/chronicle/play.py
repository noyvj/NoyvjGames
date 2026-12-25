"""Chronicle -- side exercises built only from what the player has already learned.

Glitch hunt: a few date claims where one year has been changed on purpose, clearly labelled as an exercise; the player
finds it against the sources. Nothing here changes the archive, and every solve counts in the practice ledger.
Exercise boards live only in memory; the ledger is what is saved."""

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog
from puzzle import Rng, fnv1a64
from setdata import year_of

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


ACTIONS.update({"drill_start": _act_drill_start, "drill_pick": _act_drill_pick})


def view(cset):
    return {"drill": _drill_view(cset)}


def saved():
    return {}


def merge(_data):
    pass
