"""Chronicle -- the archivist's shelves. Each section of a set is a shelf with one damaged record: the date claim of a
moment you have found there, torn into five scraps. Put each scrap back where it belongs; a wrong one slides back.

Nothing is timed and nothing is lost. A restored shelf stays restored (it is one entry in the practice ledger), and the
record torn is always one you have already seen dated. The half-mended record lives only in memory."""

import progress
from actions import _Bad
from core import S, _cur_set, _prog
from puzzle import Rng

PIECES = 5
ACTIONS = {}
READERS = {}

LINES = ("This shelf has waited patiently. So have I.",
         "Somebody filed this under a teacup.",
         "I will hold the light steady.",
         "Paper tears. Order comes back.",
         "Mind the corners. They are old friends of mine.")


def tear(text):
    """Five runs of whole words, as even as they can be."""
    words = text.split()
    size, extra = divmod(len(words), PIECES)
    out, at = [], 0
    for n in range(PIECES):
        take = size + (1 if n < extra else 0)
        out.append(" ".join(words[at:at + take]))
        at += take
    return out


def _restored(cset):
    """shelf id -> the event whose record was put back."""
    out = {}
    for ident in S["practice"].get("scraps", []):
        parts = ident.split(":")
        if len(parts) == 3 and parts[0] == cset.id and parts[2] in cset.events:
            out[parts[1]] = parts[2]
    return out


def _shelves(cset):
    """The sections with moments of their own (a mixed section would only repeat them)."""
    return [s for s in cset.sections if s.get("events")]


def _torn_event(cset, section):
    """The first found moment of the shelf whose date claim is long enough to tear."""
    learned = _prog(cset.id)["learned"]
    for event_id in section["events"]:
        claim = cset.date_claim(event_id)
        if event_id in learned and claim and len(claim["text"].split()) >= PIECES:
            return event_id
    return None


def _board(cset):
    board = S["boards"].get("scraps")
    return board if board and cset and board["set"] == cset.id else None


def _act_scraps_open(req):
    cset = _cur_set()
    section = next((s for s in _shelves(cset) if s["id"] == req.get("shelf")), None) if cset else None
    if section is None:
        raise _Bad("No such shelf.")
    shelf = section["id"]
    event_id = _restored(cset).get(shelf) or _torn_event(cset, section)
    if event_id is None:
        raise _Bad("Find one moment from this shelf in the timeline first.")
    pieces = tear(cset.date_claim(event_id)["text"])
    rng = Rng("chronicle-scraps|%s|%s" % (cset.id, event_id))
    order = rng.shuffle(list(range(PIECES)))
    if order == list(range(PIECES)):
        order = order[1:] + order[:1]
    done = shelf in _restored(cset)
    S["boards"]["scraps"] = {"set": cset.id, "shelf": shelf, "event": event_id, "order": order, "message": "",
                             "slots": list(pieces) if done else [None] * PIECES}
    return True


def _act_scraps_place(req):
    cset = _cur_set()
    board = _board(cset)
    if board is None:
        raise _Bad("Open a shelf first.")
    pieces = tear(cset.date_claim(board["event"])["text"])
    scrap, slot = req.get("scrap"), req.get("slot")
    if type(scrap) is not int or type(slot) is not int or not (0 <= scrap < PIECES and 0 <= slot < PIECES):
        raise _Bad("Pick a scrap and a place.")
    if board["slots"][slot] is not None:
        raise _Bad("That place is already mended.")
    if pieces[board["order"][scrap]] != pieces[slot]:
        board["message"] = "That scrap slides back. Try it somewhere else."
        return True
    board["slots"][slot] = pieces[slot]
    board["message"] = "It fits."
    if None not in board["slots"]:
        board["message"] = "The record is whole again."
        progress.record("scraps", "%s:%s:%s" % (cset.id, board["shelf"], board["event"]))
    return True


def _used(board, pieces):
    """Which scraps are already in a slot (equal scraps are used one at a time)."""
    left = [p for p in board["slots"] if p is not None]
    used = []
    for source in board["order"]:
        used.append(pieces[source] in left)
        if used[-1]:
            left.remove(pieces[source])
    return used


def view(cset):
    done = _restored(cset)
    shelves = [{"id": s["id"], "title": s["title"],
                "state": "restored" if s["id"] in done else ("damaged" if _torn_event(cset, s) else "waiting")}
               for s in _shelves(cset)]
    out = {"shelves": shelves, "restored": len(done), "total": len(shelves), "open": None}
    board = _board(cset)
    if board:
        claim = cset.date_claim(board["event"])
        pieces = tear(claim["text"])
        index = [s["id"] for s in _shelves(cset)].index(board["shelf"])
        used = _used(board, pieces)
        out["open"] = {"shelf": board["shelf"], "title": _shelves(cset)[index]["title"], "line": LINES[index % len(LINES)],
                       "slots": board["slots"], "placed": sum(1 for p in board["slots"] if p is not None),
                       "scraps": [{"n": n, "text": pieces[source]} for n, source in enumerate(board["order"]) if not used[n]],
                       "message": board["message"],
                       "record": {"text": claim["text"], "sources": cset.resolved_sources(claim)}
                       if None not in board["slots"] else None}
    return {"scraps": out}


ACTIONS.update({"scraps_open": _act_scraps_open, "scraps_place": _act_scraps_place})


def saved():
    return {}


def merge(_data):
    pass
