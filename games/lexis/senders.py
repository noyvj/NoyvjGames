"""Lexis -- the Evidence board's stray messages on planets 2 and 3, and naming what sends them (FY-D8).

Each case is three fragments written in that planet's own language, none of them a transmission the player
was shown, and four possible senders described by their habits. Exactly one habit fits every fragment, and
each other habit is broken by a different single fragment, so all three fragments have to be read.
deduce_senders.py proves this under every reading the planet's transmissions allow.

A habit is a test on what ONE fragment says. A planet 2 fragment says a list of (thing, size) pairs; a
planet 3 fragment says (deed, thing, size, amount), where deed is "brings", "removes" or "asks".
"""

from bridge import MARKERS
from bridge_scenes import BRIDGE_SCRIPT
from compound import all_valid_glyphs
from compound_scenes import COMPOUND_SCRIPT
from glyphs import all_paths


def _sender(sender_id, name, habit, fits):
    return {"id": sender_id, "name": name, "habit": habit, "fits": fits}


CASES = {
    "compound": {
        "title": "Three breaths on a dead channel (planet 2)",
        "intro": "No transmitter is listed for this channel. Three times it breathes, two signs in each breath.",
        "fragments": ("ku mu", "to ko", "mo tu"),
        "senders": (
            _sender("greedy", "The greedy one", "Every breath asks for at least one big thing.",
                    lambda said: any(size == "big" for _thing, size in said)),
            _sender("cold", "The cold one", "Every breath asks for fire.",
                    lambda said: any(thing == "fire" for thing, _size in said)),
            _sender("hungry", "The hungry one", "Every breath holds something to eat or drink: water or grain.",
                    lambda said: any(thing in ("water", "grain") for thing, _size in said)),
            _sender("orderly", "The orderly one", "The two things in one breath are always the same size.",
                    lambda said: len({size for _thing, size in said}) == 1),
        ),
        "answer": "hungry",
        "reveal": "The channel goes quiet, as if it is content. You write it down: something hungry, asking three "
                  "times, with nobody there to feed it.",
    },
    "bridge": {
        "title": "Orders from an empty counter (planet 3)",
        "intro": "The station was switched off for the night. These three messages reached its counter anyway.",
        "fragments": ("mu p 0110", "ko n", "to q"),
        "senders": (
            _sender("careful", "The careful one", "It never brings more than three of anything at once.",
                    lambda said: not (said[0] == "brings" and said[3] > 3)),
            _sender("caretaker", "The caretaker", "What it brings is big, what it clears away is small, and it only "
                    "asks about fire.",
                    lambda said: {"brings": said[2] == "big", "removes": said[2] == "small",
                                  "asks": said[1] == "fire"}.get(said[0], False)),
            _sender("wary", "The wary one", "It never asks about fire.",
                    lambda said: not (said[0] == "asks" and said[1] == "fire")),
            _sender("dry", "The dry one", "It never touches water, not even to take it away.",
                    lambda said: said[1] != "water"),
        ),
        "answer": "caretaker",
        "reveal": "One last click on the line. Whatever keeps the counter at night has noticed that you noticed, "
                  "and it carries on tidying.",
    },
}


def flag(case):
    """The one-way fact kept in the save once a sender is named (state.flags, so old saves load unchanged)."""
    return "named_" + case


def judge(flags, ready, case, sender):
    """Name `sender` for `case`. None when there is nothing to judge (unknown case or sender, fragments not yet
    turned up, or already named); otherwise {case, right, text}, and a right answer sets the case's flag."""
    if case not in CASES or not ready.get(case) or flags.get(flag(case)):
        return None
    data = CASES[case]
    if sender not in [s["id"] for s in data["senders"]]:
        return None
    if sender != data["answer"]:
        return {"case": case, "right": False,
                "text": "At least one fragment does not fit that habit. Nothing is lost; read them again."}
    flags[flag(case)] = True
    return {"case": case, "right": True, "text": data["reveal"]}


def _ordinal(items, item):
    return items.index(item) + 1


def _tokens(case, fragment):
    """The signs of one fragment for the page to draw, with screen-reader names by place (never by letter or
    meaning), numbered the same way as on the planet itself."""
    parts = list(dict.fromkeys(letter for _id, glyph in COMPOUND_SCRIPT for letter in glyph))
    markers = list(dict.fromkeys(t for _id, m in BRIDGE_SCRIPT for t in m.split()[1:] if t in MARKERS))
    out = []
    for token in fragment.split():
        if token in MARKERS:
            out.append({"kind": "marker", "code": token, "label": f"small sign {_ordinal(markers, token)}"})
        elif set(token) <= set("01"):
            out.append({"kind": "number", "code": token, "label": ""})
        else:
            if case == "bridge":
                label = f"thing {_ordinal(all_valid_glyphs(), token)}"
            else:
                label = "a sign of 2 parts: " + ", ".join(f"part {_ordinal(parts, c)}" for c in token)
            out.append({"kind": "glyph", "code": token, "label": label})
    return out


def view(flags, unlocked, ready):
    """The Evidence board's cases for planets already reached. Fragments and senders are sent only once every
    transmission of that planet has arrived (the evidence that makes them readable)."""
    cases = []
    for case, data in CASES.items():
        solved = bool(flags.get(flag(case)))
        if not (unlocked.get(case) or solved):
            continue
        entry = {"id": case, "title": data["title"], "ready": bool(ready.get(case)) or solved, "solved": solved}
        if entry["ready"]:
            entry["intro"] = data["intro"]
            entry["fragments"] = [_tokens(case, f) for f in data["fragments"]]
            entry["senders"] = [{k: s[k] for k in ("id", "name", "habit")} for s in data["senders"]]
        if solved:
            answer = next(s for s in data["senders"] if s["id"] == data["answer"])
            entry["answer"] = {"name": answer["name"], "habit": answer["habit"]}
            entry["reveal"] = data["reveal"]
        cases.append(entry)
    return {"cases": cases, "named": sum(bool(flags.get(flag(c))) for c in CASES), "total": len(CASES),
            "paths": all_paths()}
