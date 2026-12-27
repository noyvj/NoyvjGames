"""Tool Tidy: hang the tools in the rack by size and use so everything fits and the rack's rules are kept. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"placed": {"tool index": [row, col, turns]}}: (row, col) is the tool's first square in reading order after turning."""

import levels
import rack

CHAPTERS = levels.CHAPTERS
THING, THINGS = "rack", "racks"
REWARD_TITLE, REWARD_TITLE_ONE = "Tools in order", "New tool in good order"
BEST_WORDS = "with the builder's wish granted"
LETTERS = "ABCDEFGHIJ"

LABELS = {
    "first_solve": "A Place for It", "five_solves": "Tidy Habit", "one_chapter": "Whole Wall Sorted", "half_way": "Halfway round the Shop",
    "all_solved": "Quartermaster", "own_hands": "My Own System", "second_opinion": "Second Opinion", "best_one": "Wish Granted",
    "best_ten": "The Builder Beams", "best_all": "Better than New", "low_load": "Nothing on Your Toes", "masters": "Master's Rack",
}
EXTRA = (
    ("low_load", "Solve a rack with the heavy-things-low rule.", 1, lambda w: sum(1 for i in w.solved_ids if ["low"] in w.by_id[i]["rules"])),
    ("masters", "Solve one of the master's racks.", 1, lambda w: sum(1 for i in w.solved_ids if i.startswith("d"))),
)
ABOUT = {
    "framing": "The builder's tools are in a heap. A tidy rack means a hand finds what it needs without looking, and building goes faster. "
               "The builder and the rules of the house are invented.",
    "how": [
        "Pick a tool from the heap, turn it if you like, then tap the square where its dotted corner should go.",
        "Tap a hanging tool to take it down again.",
        "Hang every tool and keep every rule in the list. Each rule shows whether it is kept as you go.",
        "The builder also has a wish. Solving counts without it; granting it too is the best result.",
        "Keys: arrows move across the rack, R turns the chosen tool, U undoes, C clears, N goes to the next rack, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every rack is proved tidy-able, wish and all.",
               "Every rack is open from the start."],
}


def start(level):
    return {"placed": {}}


def shape(level, index, turns):
    return rack.turn(level["tools"][index][2], turns)


def squares(level, index, place):
    r, c, turns = place
    return [(r + dr, c + dc) for dr, dc in shape(level, index, turns)]


def hung(level, work):
    """{tool index: squares} for the tools on the rack."""
    return {int(k): squares(level, int(k), v) for k, v in work["placed"].items()}


def blocked(level):
    return {tuple(b) for b in level["blocked"]}


def occupied(level, placed):
    return {s: int(k) for k, place in placed.items() for s in squares(level, int(k), place)}


def fit(level, placed, index, turns, r, c):
    """Where the tool hangs when square (r, c) is tapped, or None."""
    taken = occupied(level, {k: v for k, v in placed.items() if k != str(index)})
    walls = blocked(level)
    for dr, dc in shape(level, index, turns):
        at = [r - dr, c - dc, turns]
        if all(0 <= y < level["rows"] and 0 <= x < level["cols"] and (y, x) not in walls and (y, x) not in taken
               for y, x in squares(level, index, at)):
            return at
    return None


def solved(level, work):
    if len(work["placed"]) != len(level["tools"]):
        return False
    placed = hung(level, work)
    return all(rack.rule_met(level, rule, placed) for rule in level["rules"])


def move(level, work, request):
    placed = dict(work["placed"])
    index, what = request.get("tool"), request.get("do")
    if type(index) is not int or not 0 <= index < len(level["tools"]):
        return None, "There is no such tool."
    name, key = level["tools"][index][0], str(index)
    if what == "lift":
        if key not in placed:
            return None, "That tool is still in the heap."
        del placed[key]
        return {"placed": placed}, "%s taken down." % name
    turns, r, c = request.get("turns"), request.get("r"), request.get("c")
    if what != "place" or not all(type(v) is int for v in (turns, r, c)) or not 0 <= turns <= 3:
        return None, "There is no such move."
    at = fit(level, placed, index, turns, r, c)
    if at is None:
        return None, "%s does not fit there." % name
    placed[key] = at
    return {"placed": placed}, "%s hung." % name


def clean(level, data):
    placed = data.get("placed") if isinstance(data, dict) else None
    if not isinstance(placed, dict):
        return None
    out, taken = {}, blocked(level)
    for key, place in placed.items():
        if (key not in [str(i) for i in range(len(level["tools"]))] or not isinstance(place, list) or len(place) != 3
                or not all(type(v) is int for v in place) or not 0 <= place[2] <= 3):
            return None
        cells = set(squares(level, int(key), place))
        if cells & taken or not all(0 <= y < level["rows"] and 0 <= x < level["cols"] for y, x in cells):
            return None
        taken |= cells
        out[key] = list(place)
    return {"placed": out}


def wish_met(level, work):
    return rack.rule_met(level, level["wish"], hung(level, work))


def score(level, work):
    return 0 if wish_met(level, work) else 1


def par(level):
    return 0


def score_words(level, work):
    state = ""
    if solved(level, work):
        state = " Granted." if wish_met(level, work) else " Not this time."
    return "The builder's wish: %s%s" % (rack.rule_words(level, level["wish"]), state)


def status(level, work):
    if solved(level, work):
        return "Every tool has its place."
    placed = hung(level, work)
    broken = sum(1 for rule in level["rules"] if not rack.rule_met(level, rule, placed))
    words = "%d of %d tools hung." % (len(placed), len(level["tools"]))
    if broken:
        words += " %d rule%s not kept yet." % (broken, "" if broken == 1 else "s")
    return words


def place_of(level, index, cells):
    cells = sorted(tuple(s) for s in cells)
    for turns in range(4):
        if shape(level, index, turns) == rack.normal(cells):
            return [cells[0][0], cells[0][1], turns]
    raise ValueError("not this tool")


def answer(level, work):
    return {"placed": {str(i): place_of(level, i, cells) for i, cells in enumerate(level["answer"])}}


def _completion(level, placed):
    """A tidy rack that keeps what already hangs, the wish included when it can be."""
    found = rack.solve(level, placed, extra=[level["wish"]]) or rack.solve(level, placed)
    return found[0] if found else None


def _spot(cells):
    r, c = sorted(cells)[0]
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    words = " ".join("%s at %s." % (level["tools"][i][0], _spot(cells)) for i, cells in enumerate(level["answer"]))
    placed = hung(level, work)
    found = _completion(level, placed)
    if found is not None:
        index = min((i for i in found if i not in placed), key=lambda i: (-len(found[i]), i))
        name = level["tools"][index][0]
        return {"nudge": "Find a place for the %s next." % name,
                "hint": "Hang the %s on the dashed squares, from %s." % (name.lower(), _spot(found[index])),
                "answer": words, "marks": {"tool": index, "cells": [list(s) for s in found[index]]}}
    for index in sorted(placed, key=lambda i: (len(placed[i]), i)):
        if _completion(level, {k: v for k, v in placed.items() if k != index}) is not None:
            name = level["tools"][index][0]
            return {"nudge": "One hanging tool spoils the rack.", "hint": "Take down the %s." % name.lower(), "answer": words,
                    "marks": {"tool": index, "cells": [list(s) for s in placed[index]]}}
    return {"nudge": "Several tools are in the wrong place.", "hint": "Clear the rack and hang the largest tool first.", "answer": words, "marks": {}}


def board(level, work, marks):
    placed = hung(level, work)
    taken = occupied(level, work["placed"])
    walls = blocked(level)
    tools = []
    for i, (name, use, form, flags) in enumerate(level["tools"]):
        tools.append({"id": i, "letter": LETTERS[i], "name": name, "use": rack.USES[use], "tone": list(rack.USES).index(use),
                      "heavy": "H" in flags, "daily": "D" in flags, "placed": i in placed, "turn": work["placed"].get(str(i), [0, 0, 0])[2],
                      "shapes": [[list(s) for s in shape(level, i, t)] for t in range(4)]})
    cells = [[None if (r, c) in walls else {"tool": taken.get((r, c), -1)} for c in range(level["cols"])] for r in range(level["rows"])]
    return {"rows": level["rows"], "cols": level["cols"], "cells": cells, "tools": tools, "marks": marks,
            "rules": [{"text": rack.rule_words(level, rule), "kept": rack.rule_met(level, rule, placed), "started": bool(placed)}
                      for rule in level["rules"]],
            "wish": {"text": rack.rule_words(level, level["wish"]), "kept": wish_met(level, work)}}
