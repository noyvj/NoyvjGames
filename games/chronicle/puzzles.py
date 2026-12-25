"""Chronicle -- two more exercises on learned moments.

Shortest chain: join two moments through steps the set supports: a cause link the player has confirmed, a person in
both, or the same place. Only a cause link says one led to another; the page says which kind each step is.
Every solve counts in the practice ledger. Boards live only in memory."""

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog
from play import _board, _code, _learned, _open, _rng, _turn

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


ACTIONS.update({"chain_start": _act_chain_start, "chain_step": _act_chain_step, "chain_back": _act_chain_back})


def view(cset):
    return {"chain": _chain_view(cset)}


def saved():
    return {}


def merge(_data):
    pass
