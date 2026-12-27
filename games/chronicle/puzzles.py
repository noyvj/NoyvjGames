"""Chronicle -- two more exercises on learned moments, and the two-player timeline.

Shared timeline: each player holds half of six cards and places their own; the whole board travels as a short
code, with no server and no chat. It uses any moment of the set and adds nothing to the archive.

Case file: one found moment is sealed; open clues drawn from its sourced facts and name it.
Shortest chain: join two moments through steps the set supports: a cause link the player has confirmed, a person in
both, or the same place. Only a cause link says one led to another; the page says which kind each step is.
Every solve counts in the practice ledger."""

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog
from play import _board, _code, _learned, _open, _rng, _turn
from puzzle import Rng, fnv1a64, span_words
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
    out = [("The century", "It happened in %s." % span_words(year, 100)),
           ("The decade", "It happened in %s." % span_words(year, 10))]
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


# ---- a shared timeline: two players, half the cards each, passed back and forth as a short code -------------------------

PAIR_SIZE = 6


def pair_cards(cset, seed):
    """(cards in dealing order, the right order). Player 1 holds the 1st, 3rd and 5th card, player 2 the others."""
    rng = Rng("chronicle-pair|%s|%s|%d" % (cset.id, cset.version, seed))
    seen, pool = set(), []
    for event_id in rng.shuffle(cset.event_order):
        key = event_key(cset.events[event_id])
        if key not in seen:
            seen.add(key)
            pool.append(event_id)
    cards = pool[:PAIR_SIZE]
    return cards, sorted(cards, key=lambda e: event_key(cset.events[e]))


def pair_code(board):
    body = "CH2.%s.%d.%s.%s" % (board["set"], board["seed"],
                                "".join("-" if c is None else str(c) for c in board["slots"]),
                                "".join("1" if x else "0" for x in board["locked"]))
    return "%s.%04x" % (body, fnv1a64(body) & 0xFFFF)


def read_code(code):
    """The board a code describes, or None for anything that is not exactly one this game wrote."""
    parts = str(code).strip().split(".") if isinstance(code, str) and len(code) <= 120 else []
    if len(parts) != 6 or parts[0] != "CH2" or parts[1] not in SETS or not parts[2].isdigit() or len(parts[2]) > 5:
        return None
    _magic, set_id, seed, slots, locked, _check = parts
    if len(slots) != PAIR_SIZE or len(locked) != PAIR_SIZE or set(slots) - set("-012345") or set(locked) - set("01"):
        return None
    board = {"set": set_id, "seed": int(seed), "slots": [None if c == "-" else int(c) for c in slots],
             "locked": [x == "1" for x in locked]}
    used = [c for c in board["slots"] if c is not None]
    cards, answer = pair_cards(SETS[set_id], board["seed"])
    if len(used) != len(set(used)) or pair_code(board) != ".".join(parts):
        return None
    for n, lock in enumerate(board["locked"]):
        if lock and (board["slots"][n] is None or cards[board["slots"][n]] != answer[n]):
            return None
    return dict(board, message="")


def _pair_solved(board):
    if all(board["locked"]):
        progress.record("pair", "%s:%d" % (board["set"], board["seed"]))


def _act_pair_new(_req):
    cset = _cur_set()
    if cset is None or len(pair_cards(cset, 0)[0]) < PAIR_SIZE:
        raise _Bad("This set is too small for a shared timeline.")
    seed = (_turn("pair") * 37 + progress.understood()["total"]) % 10000
    S["boards"]["pair"] = {"set": cset.id, "seed": seed, "slots": [None] * PAIR_SIZE, "locked": [False] * PAIR_SIZE,
                           "seat": 1, "message": "New shared timeline. You are player 1."}
    return True


def _act_pair_join(req):
    board = read_code(req.get("code"))
    if board is None:
        raise _Bad("That code did not read. Check that all of it was copied.")
    old = S["boards"].get("pair")
    same = old and (old["set"], old["seed"]) == (board["set"], board["seed"])
    board["seat"] = old["seat"] if same else 2
    board["message"] = "Code read. You are player %d." % board["seat"]
    S["boards"]["pair"] = board
    S["settings"]["set"] = board["set"]
    _pair_solved(board)
    return True


def _pair_open():
    board = _board("pair")
    if board is None or all(board["locked"]):
        raise _Bad("Start a shared timeline or read a friend's code first.")
    return board


def _act_pair_seat(req):
    board = _pair_open()
    if req.get("seat") not in (1, 2):
        raise _Bad("Choose player 1 or player 2.")
    board["seat"] = req["seat"]
    board["message"] = "You are player %d." % board["seat"]
    return True


def _mine(board, card):
    return card % 2 == board["seat"] - 1


def _act_pair_place(req):
    board = _pair_open()
    card, slot = req.get("card"), req.get("slot")
    if type(card) is not int or type(slot) is not int or not (0 <= card < PAIR_SIZE and 0 <= slot < PAIR_SIZE):
        raise _Bad("Pick one of your cards and a place.")
    slots = board["slots"]
    here = slots.index(card) if card in slots else None
    if not _mine(board, card) or (here is not None and board["locked"][here]):
        raise _Bad("That card is not yours to move.")
    if slots[slot] is not None and slots[slot] != card:
        raise _Bad("That place is taken.")
    if here is not None:
        slots[here] = None
    slots[slot] = card
    board["message"] = "Placed."
    return True


def _act_pair_take(req):
    board = _pair_open()
    slot = req.get("slot")
    if type(slot) is not int or not 0 <= slot < PAIR_SIZE or board["slots"][slot] is None:
        raise _Bad("Nothing to take back there.")
    if board["locked"][slot] or not _mine(board, board["slots"][slot]):
        raise _Bad("That card is not yours to move.")
    board["slots"][slot] = None
    board["message"] = "Taken back."
    return True


def _act_pair_check(_req):
    board = _pair_open()
    if any(c is None for c in board["slots"]):
        raise _Bad("All six places need a card first.")
    cards, answer = pair_cards(SETS[board["set"]], board["seed"])
    board["locked"] = [cards[c] == answer[n] for n, c in enumerate(board["slots"])]
    right = sum(board["locked"])
    board["message"] = ("Solved together: all six are in order. Send the code so your friend sees it." if right == PAIR_SIZE
                        else "%d of 6 are right and locked. Each of you can move your own cards." % right)
    _pair_solved(board)
    return True


def _pair_view(cset):
    board = _board("pair", cset)
    out = {"count": progress.count("pair"), "slots": None}
    if board is None:
        return out
    cards, _answer = pair_cards(cset, board["seed"])
    rows = [{"n": n, "title": cset.events[e]["title"], "mine": _mine(board, n), "placed": n in board["slots"]}
            for n, e in enumerate(cards)]
    out.update(seat=board["seat"], code=pair_code(board), message=board["message"], solved=all(board["locked"]),
               full=all(c is not None for c in board["slots"]), cards=rows,
               slots=[{"n": n, "card": c, "title": None if c is None else rows[c]["title"], "locked": board["locked"][n],
                       "mine": c is not None and rows[c]["mine"]} for n, c in enumerate(board["slots"])])
    return out


ACTIONS.update({"pair_new": _act_pair_new, "pair_join": _act_pair_join, "pair_seat": _act_pair_seat,
                "pair_place": _act_pair_place, "pair_take": _act_pair_take, "pair_check": _act_pair_check})
ACTIONS.update({"case_start": _act_case_start, "case_open": _act_case_open, "case_name": _act_case_name})
ACTIONS.update({"chain_start": _act_chain_start, "chain_step": _act_chain_step, "chain_back": _act_chain_back})


def view(cset):
    return {"chain": _chain_view(cset), "case": _case_view(cset), "pair": _pair_view(cset)}


def saved():
    board = S["boards"].get("pair")
    return {"pair": {"code": pair_code(board), "seat": board["seat"]}} if board else {}


def merge(data):
    raw = data.get("pair")
    if "pair" not in S["boards"] and isinstance(raw, dict) and raw.get("seat") in (1, 2):
        board = read_code(raw.get("code"))
        if board:
            S["boards"]["pair"] = dict(board, seat=raw["seat"])
