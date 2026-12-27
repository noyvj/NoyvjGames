"""Chronicle -- the class review: five cards from what the player has learned, short enough for a gap in the day.

Every answer is saved as it is given, so closing the page keeps the place. A card that was ready in Review moves on
the same ladder as in Review; a card used to fill the five leaves the schedule alone. A finished run counts in the
practice ledger."""

import progress
import review as rv
from actions import _Bad
from core import S, SETS, _claim_view, _cur_set, _prog, known_set
from puzzle import fnv1a64
from views import REVIEW_LABELS

CARDS = 5
ACTIONS = {}
READERS = {}


def _question(cset, card):
    return rv.make_question(cset, _prog(cset.id), card["key"], card["asked"], REVIEW_LABELS)


def _pick(cset):
    """Up to five (key, asked, ready): what Review has ready first, then other learned facts."""
    prog, day = _prog(cset.id), S["day"]
    ready = [k for k, _q in rv.ready_questions(cset, prog, prog["srs"], day, REVIEW_LABELS, limit=CARDS)]
    cards = []
    for key in ready + [k for k in rv.all_keys(cset, prog) if k not in ready]:
        card = {"key": key, "asked": prog["srs"].get(key, rv.new_record())["asked"], "ready": key in ready, "right": None}
        if len(cards) < CARDS and _question(cset, card) is not None:
            cards.append(card)
    return cards


def _run():
    """The run in progress for the current set, or None."""
    run, cset = S["classrun"], _cur_set()
    return run if run and cset and run["set"] == cset.id else None


def _act_class_start(_req):
    cset = _cur_set()
    cards = _pick(cset) if cset else []
    if not cards:
        raise _Bad("Learn a few facts first: they become the cards.")
    S["classrun"] = {"set": cset.id, "cards": cards, "at": 0}
    return True


def _act_class_answer(req):
    run = _run()
    if run is None or run["at"] >= len(run["cards"]):
        raise _Bad("No class review is open.")
    cset, card = SETS[run["set"]], run["cards"][run["at"]]
    if card["right"] is not None:
        raise _Bad("Press Next card to move on.")
    q = _question(cset, card)
    choice = req.get("choice")
    if q is None or choice not in [o["id"] for o in q["options"]]:
        raise _Bad("Pick one of the listed options.")
    card["right"] = choice == q["answer"]
    if card["ready"]:
        srs = _prog(cset.id)["srs"]
        srs[card["key"]] = rv.after_answer(srs.get(card["key"]) or rv.new_record(), S["day"], card["right"])
    return True


def _act_class_next(_req):
    run = _run()
    if run is None or run["at"] >= len(run["cards"]) or run["cards"][run["at"]]["right"] is None:
        raise _Bad("Answer the card first.")
    run["at"] += 1
    if run["at"] == len(run["cards"]):
        keys = ",".join(c["key"] for c in run["cards"])
        progress.record("class", "%s:%d:%x" % (run["set"], S["day"], fnv1a64(keys)))
    return True


ACTIONS.update({"class_start": _act_class_start, "class_answer": _act_class_answer, "class_next": _act_class_next})


def view(cset):
    run = S["classrun"]
    out = {"card": None, "finished": None, "can_start": bool(rv.all_keys(cset, _prog(cset.id))), "count": progress.count("class")}
    if not run or run["set"] != cset.id:
        return {"classrun": out}
    cards = run["cards"]
    if run["at"] >= len(cards):
        out["finished"] = {"right": sum(1 for c in cards if c["right"]), "total": len(cards)}
        return {"classrun": out}
    card = cards[run["at"]]
    q = _question(cset, card)
    if q is None:
        return {"classrun": out}
    shown = {"n": run["at"] + 1, "total": len(cards), "prompt": q["prompt"], "context": q["context"],
             "options": q["options"], "answered": card["right"] is not None}
    if card["right"] is not None:
        label = next(o["label"] for o in q["options"] if o["id"] == q["answer"])
        claim = rv.claim_for(cset, card["key"])
        shown["message"] = ("That matches the sources." if card["right"]
                            else "Not this time. The sources say: %s. Nothing is taken away." % label)
        shown["claim"] = _claim_view(cset, claim) if claim else None
    out["card"] = shown
    return {"classrun": out}


def saved():
    run = S["classrun"]
    if not run or run["at"] >= len(run["cards"]):
        return {}
    return {"classrun": {"set": run["set"], "at": run["at"], "cards": [dict(c) for c in run["cards"]]}}


def merge(data):
    raw = data.get("classrun")
    held = S["classrun"]
    if (held and held["at"] < len(held["cards"])) or not isinstance(raw, dict) or not known_set(raw.get("set")):
        return
    cset, cards, at = SETS[raw["set"]], raw.get("cards"), raw.get("at")
    if not isinstance(cards, list) or not 1 <= len(cards) <= CARDS or type(at) is not int or not 0 <= at < len(cards):
        return
    clean = []
    for c in cards:
        if not (isinstance(c, dict) and isinstance(c.get("key"), str) and type(c.get("asked")) is int
                and 0 <= c["asked"] <= 100000 and c.get("right") in (True, False, None)):
            return
        card = {"key": c["key"], "asked": c["asked"], "ready": c.get("ready") is True, "right": c.get("right")}
        if _question(cset, card) is None:
            return
        clean.append(card)
    S["classrun"] = {"set": cset.id, "at": at, "cards": clean}
