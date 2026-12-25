"""Chronicle -- two more exercises on learned moments.

Case file: one found moment is sealed; open clues drawn from its sourced facts and name it.
Shortest chain: join two moments through steps the set supports: a cause link the player has confirmed, a person in
both, or the same place. Only a cause link says one led to another; the page says which kind each step is.
Every solve counts in the practice ledger. Boards live only in memory."""

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog
from play import _board, _code, _learned, _open, _rng, _turn
from setdata import event_key, year_of

ACTIONS = {}
READERS = {}


def _name(cset, event_id):
    return "\u201c%s\u201d" % cset.events[event_id]["title"]


# ---- shortest chain --------------------------------------------------------------------------------------------------


def links(cset, threads, a, b):
    """The ways two moments are joined, in words; empty when the set gives none the player can use."""
    if a == b:
        return []
    out = []
    for rid in threads:
        r = cset.relation_by_id.get(rid)
        if r and {r["from"], r["to"]} == {a, b}:
            out.append("a cause link: %s led to %s" % (_name(cset, r["from"]), _name(cset, r["to"])))
    ea, eb = cset.events[a], cset.events[b]
    out += ["%s is part of both" % cset.people[p]["name"] for p in ea.get("people", []) if p in eb.get("people", [])]
    if ea.get("place") and ea.get("place") == eb.get("place"):
        out.append("both happened at %s" % cset.places[ea["place"]]["name"])
    return out


def distances(cset, threads, pool, start):
    """Fewest steps from start to every moment it can reach."""
    far, edge = {start: 0}, [start]
    while edge:
        nxt = []
        for a in edge:
            for b in pool:
                if b not in far and links(cset, threads, a, b):
                    far[b] = far[a] + 1
                    nxt.append(b)
        edge = nxt
    return far


def chain_pairs(cset):
    """Every (start, goal, steps) that needs at least two steps, longest first."""
    pool, threads = _learned(cset), sorted(_prog(cset.id)["threads"])
    out = []
    for n, a in enumerate(pool):
        far = distances(cset, threads, pool, a)
        out += [(a, b, far[b]) for b in pool[n + 1:] if far.get(b, 0) >= 2]
    return sorted(out, key=lambda x: -x[2])


def medal(steps, best):
    return "gold" if steps == best else ("silver" if steps == best + 1 else "bronze")


def _act_chain_start(_req):
    cset = _cur_set()
    pairs = chain_pairs(cset) if cset else []
    if not pairs:
        raise _Bad("No two moments you have found are two or more steps apart yet. Find more, then try again.")
    turn = _turn("chain")
    rng = _rng("chain", cset, turn)
    top = [p for p in pairs if p[2] == pairs[0][2]]          # the farthest first, then any pair
    a, b, best = (top if turn % 2 == 0 else pairs)[rng.below(len(top if turn % 2 == 0 else pairs))]
    S["boards"]["chain"] = {"set": cset.id, "path": [a], "goal": b, "best": best, "status": "playing", "message": ""}
    return True


def _act_chain_step(req):
    board, cset = _open("chain")
    event_id = req.get("event")
    if event_id not in _learned(cset) or event_id in board["path"]:
        raise _Bad("Pick a moment that is not in the chain yet.")
    why = links(cset, sorted(_prog(cset.id)["threads"]), board["path"][-1], event_id)
    if not why:
        board["message"] = "No step there: nothing you have found joins those two."
        return True
    board["path"].append(event_id)
    board["message"] = "Step added: %s." % why[0]
    if event_id == board["goal"]:
        steps = len(board["path"]) - 1
        board["status"], board["medal"] = "solved", medal(steps, board["best"])
        board["message"] = "Chain complete in %d steps. The shortest is %d." % (steps, board["best"])
        progress.record("chain", _code(cset, board["path"][0], board["goal"]))
    return True


def _act_chain_back(_req):
    board, _cset = _open("chain")
    if len(board["path"]) < 2:
        raise _Bad("There is no step to take back.")
    board["path"].pop()
    board["message"] = "Took the last step back."
    return True


def _chain_view(cset):
    board = _board("chain", cset)
    out = {"can_start": bool(chain_pairs(cset)), "count": progress.count("chain"), "path": None}
    if board is None:
        return out
    threads = sorted(_prog(cset.id)["threads"])
    path = board["path"]
    out.update(path=[{"id": e, "title": cset.events[e]["title"],
                      "why": links(cset, threads, path[n - 1], e)[0] if n else None} for n, e in enumerate(path)],
               goal=cset.events[board["goal"]]["title"], status=board["status"], message=board["message"],
               medal=board.get("medal"), can_back=len(path) > 1 and board["status"] == "playing",
               choices=[{"id": e, "title": cset.events[e]["title"]} for e in _learned(cset) if e not in path])
    return out


# ---- case file: which found moment is in the sealed file? -------------------------------------------------------------

CASE_MIN = 6
CASE_SUSPECTS = 8


def case_clues(cset, hidden, suspects):
    """(heading, clue) pairs about the hidden moment, each a plain fact from the set's sourced data."""
    e = cset.events[hidden]
    year = year_of(e)
    out = [("The century", "It happened in the %d00s." % (year // 100)),
           ("The decade", "It happened in the %d0s." % (year // 10))]
    if e.get("people"):
        out.append(("A person", "%s is part of it." % cset.people[e["people"][0]]["name"]))
    else:
        out.append(("A person", "No person in this set's cast is part of it."))
    out.append(("The place", "It happened at %s." % cset.places[e["place"]]["name"] if e.get("place")
                else "The set records no place for it."))
    others = [s for s in suspects if s != hidden]
    earlier = [s for s in others if event_key(cset.events[s]) < event_key(e)]
    middle = others[len(others) // 2]
    out.append(("Before or after", "It happened %s %s." % ("after" if middle in earlier else "before", _name(cset, middle))))
    publishers = sorted({s["institution"] for s in cset.resolved_sources(cset.date_claim(hidden))})
    out.append(("Who records it", "Its date is published by %s." % "; ".join(publishers)))
    return out


def _act_case_start(_req):
    cset = _cur_set()
    pool = _learned(cset) if cset else []
    if len(pool) < CASE_MIN:
        raise _Bad("Find at least six moments first: they are the suspects.")
    rng = _rng("case", cset, _turn("case"))
    suspects = rng.sample(pool, min(CASE_SUSPECTS, len(pool)))
    S["boards"]["case"] = {"set": cset.id, "suspects": suspects, "hidden": suspects[rng.below(len(suspects))],
                           "open": [], "ruled": [], "status": "playing", "message": ""}
    return True


def _act_case_open(req):
    board, cset = _open("case")
    n = req.get("clue")
    if type(n) is not int or not 0 <= n < len(case_clues(cset, board["hidden"], board["suspects"])):
        raise _Bad("No such clue.")
    if n in board["open"]:
        return False
    board["open"].append(n)
    return True


def _act_case_name(req):
    board, cset = _open("case")
    event_id = req.get("event")
    if event_id not in board["suspects"] or event_id in board["ruled"]:
        raise _Bad("Name one of the remaining moments.")
    if event_id != board["hidden"]:
        board["ruled"].append(event_id)
        board["message"] = "Not %s. It is ruled out, and you can carry on." % _name(cset, event_id)
        return True
    opened = len(board["open"])
    stars = 3 if opened <= 2 and not board["ruled"] else (2 if opened <= 4 and len(board["ruled"]) <= 1 else 1)
    board.update(status="solved", stars=stars, message="Case closed with %d %s opened." %
                 (opened, "clue" if opened == 1 else "clues"))
    progress.record("case", "%s:%s" % (cset.id, board["hidden"]))
    return True


def _case_view(cset):
    board = _board("case", cset)
    out = {"can_start": len(_learned(cset)) >= CASE_MIN, "count": progress.count("case"), "suspects": None}
    if board is None:
        return out
    clues = case_clues(cset, board["hidden"], board["suspects"])
    out.update(clues=[{"n": n, "heading": head, "text": text if n in board["open"] or board["status"] == "solved" else None}
                      for n, (head, text) in enumerate(clues)],
               suspects=[{"id": e, "title": cset.events[e]["title"], "ruled": e in board["ruled"]} for e in board["suspects"]],
               status=board["status"], message=board["message"], stars=board.get("stars"))
    if board["status"] == "solved":
        claim = cset.date_claim(board["hidden"])
        out["answer"] = {"title": cset.events[board["hidden"]]["title"], "text": claim["text"],
                         "sources": cset.resolved_sources(claim)}
    return out


ACTIONS.update({"case_start": _act_case_start, "case_open": _act_case_open, "case_name": _act_case_name})
ACTIONS.update({"chain_start": _act_chain_start, "chain_step": _act_chain_step, "chain_back": _act_chain_back})


def view(cset):
    return {"chain": _chain_view(cset), "case": _case_view(cset)}


def saved():
    return {}


def merge(_data):
    pass
