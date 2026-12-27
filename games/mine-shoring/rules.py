"""Shoring: stand props so that no span of tunnel roof is too long. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"props": [[r, c], ...]}. The solver is spans.py."""

import levels
import spans

CHAPTERS = levels.CHAPTERS
THING, THINGS = "gallery", "galleries"
REWARD_TITLE, REWARD_TITLE_ONE = "Shored workings", "Safe to walk"
BEST_WORDS = "with the fewest props"

LABELS = {
    "first_solve": "First Prop", "five_solves": "Timber Hand", "one_chapter": "A Whole District", "half_way": "Halfway Shored",
    "all_solved": "Master Timberer", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "Not a Stick Wasted",
    "best_ten": "Ten Tidy Galleries", "best_all": "Every Stick Counted",
}
ABOUT = {
    "framing": "The old tunnels sag where the roof runs too far without support. Stand timber props until every span is short enough to trust. The mine "
               "is invented.",
    "how": [
        "A span is a straight run of tunnel, across or down, with no prop and no rock breaking it.",
        "Each gallery says how long a span may be. Squares in a span that is too long are cracked and marked with !.",
        "Tap a tunnel square to stand a prop, and tap it again to take it back. No prop can stand on cart rails.",
        "The cart carries a set number of props. Using the fewest possible is the best result.",
        "Keys: arrows move, Enter acts, U undoes, C clears, N goes to the next gallery, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing falls: a long span is only a mark until you fix it.", "No luck: every gallery is checked by a solver.",
               "Every gallery is open from the start."],
}


def _props(work):
    return {tuple(p) for p in work["props"]}


def _pack(props):
    return {"props": [list(p) for p in sorted(props)]}


def start(level):
    return {"props": []}


def solved(level, work):
    return len(work["props"]) <= level["stock"] and not spans.long_spans(level["map"], level["span"], _props(work))


def score(level, work):
    return len(work["props"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d prop%s used. The fewest possible is %d." % (len(work["props"]), "" if len(work["props"]) == 1 else "s", par(level))


def move(level, work, request):
    r, c, tunnels = request.get("r"), request.get("c"), level["map"]
    if request.get("do") != "prop" or type(r) is not int or type(c) is not int or not (0 <= r < len(tunnels) and 0 <= c < len(tunnels[0])):
        return None, "There is no such move."
    props = _props(work)
    if (r, c) in props:
        return _pack(props - {(r, c)}), "Prop taken back."
    if tunnels[r][c] == "#":
        return None, "That is solid rock."
    if tunnels[r][c] == "x":
        return None, "No prop can stand on the rails."
    if len(props) >= level["stock"]:
        return None, "The cart is empty. Take a prop back first."
    return _pack(props | {(r, c)}), "Prop stood."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"props"} or not isinstance(data["props"], list) or len(data["props"]) > level["stock"]:
        return None
    tunnels, props = level["map"], set()
    for p in data["props"]:
        if not isinstance(p, list) or len(p) != 2 or not all(type(v) is int for v in p):
            return None
        r, c = p
        if not (0 <= r < len(tunnels) and 0 <= c < len(tunnels[0])) or tunnels[r][c] != "." or (r, c) in props:
            return None
        props.add((r, c))
    return _pack(props)


def answer(level, work):
    return _pack(tuple(p) for p in level["solution"])


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def hint(level, work):
    tunnels, limit, props = level["map"], level["span"], _props(work)
    whole = "A best placing: %s." % "; ".join(_at(p) for p in level["solution"])
    more = spans.fewest(tunnels, limit, props, level["stock"] - len(props))
    if more is None:
        keep = {tuple(p) for p in level["solution"]}
        spare = sorted(props - keep)[0]
        return {"nudge": "The props left in the cart cannot finish this from here.", "hint": "Take back the prop at %s." % _at(spare), "answer": whole,
                "marks": {"cells": [list(spare)]}}
    if not more:
        return {"nudge": "Every span holds.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    bad = spans.long_spans(tunnels, limit, props)[0]
    cell = next((p for p in sorted(more) if p in bad), sorted(more)[0])
    return {"nudge": "Look at the long span starting at %s." % _at(bad[0]), "hint": "A prop at %s helps you finish." % _at(cell), "answer": whole,
            "marks": {"cells": [list(cell)]}}


def status(level, work):
    left, bad = level["stock"] - len(work["props"]), len(spans.long_spans(level["map"], level["span"], _props(work)))
    if not bad:
        return "Every span holds. %d prop%s left in the cart." % (left, "" if left == 1 else "s")
    return "%d span%s too long. %d prop%s left in the cart." % (bad, " is" if bad == 1 else "s are", left, "" if left == 1 else "s")


def board(level, work, marks):
    tunnels, props = level["map"], _props(work)
    cracked = {cell for span in spans.long_spans(tunnels, level["span"], props) for cell in span}
    cells = [[{"kind": {"#": "rock", ".": "tunnel", "x": "rail"}[ch], "prop": (r, c) in props, "long": (r, c) in cracked}
              for c, ch in enumerate(row)] for r, row in enumerate(tunnels)]
    return {"rows": len(tunnels), "cols": len(tunnels[0]), "cells": cells, "span": level["span"], "done": solved(level, work), "marks": marks}
