"""R4-PG-18 rule tiles: the panel. Tap a word tile, then a plant; tap a finished rule to take the word back."""

from grid_book import book_count, book_get, book_set
from grid_deck import btn, panel, para
from grid_tiles import EFFECTS, PLANTS, PUZZLE_COUNT, SMOKE, build_city, make_puzzle, solved

_play = {"number": 1, "placed": {}, "held": -1, "result": ""}


def _open(number):
    _play.update(number=number, placed={}, held=-1, result="")


def _free_tiles(puzzle):
    """Indexes of the tiles not yet on a plant."""
    used = list(_play["placed"].values())
    out = []
    for index, effect in enumerate(puzzle["tiles"]):
        if effect in used:
            used.remove(effect)
        else:
            out.append(index)
    return out


def tiles_body():
    number = _play["number"]
    out = para(f"The rules of this city are words. Move them so the builder, who always buys the most power per coin, "
               f"meets the goal. Solved {book_count('tiles:')} of {PUZZLE_COUNT}.")
    out += "".join(btn("tiles-open", f"{n}{' ✔' if book_get(f'tiles:{n}') else ''}", n, pressed=n == number)
                   for n in range(1, PUZZLE_COUNT + 1))
    puzzle = make_puzzle(number)
    out += para(f"Puzzle {number}. Budget {puzzle['budget']}. Goal: at least {puzzle['power']} power with smoke "
                f"{puzzle['smoke']} or less.", "callout")
    free = _free_tiles(puzzle)
    if free:
        out += "<p>Word tiles: " + " ".join(
            btn("tiles-take", EFFECTS[puzzle["tiles"][i]], i, pressed=_play["held"] == i) for i in free) + "</p>"
    for plant in PLANTS:
        cost, power, sites = puzzle["plants"][plant]
        effect = _play["placed"].get(plant)
        rule = f"{plant} {EFFECTS[effect]}" if effect else plant
        out += ('<div class="deck-row">' + btn("tiles-put", rule, plant, pressed=bool(effect))
                + f" cost {cost}, power {power}, smoke {SMOKE[plant]}, sites {sites}</div>")
    out += btn("tiles-run", "Run the city", disabled=bool(free)) + " " + btn("tiles-clear", "Take all words back")
    if _play["result"]:
        out += para(_play["result"], "status-line")
    return out


def _open_action(arg, value):
    _open(int(arg))


def _take(arg, value):
    _play["held"] = -1 if _play["held"] == int(arg) else int(arg)


def _put(arg, value):
    puzzle = make_puzzle(_play["number"])
    _play["result"] = ""
    if _play["held"] >= 0 and _play["held"] in _free_tiles(puzzle):
        _play["placed"][arg] = puzzle["tiles"][_play["held"]]
        _play["held"] = -1
    else:
        _play["placed"].pop(arg, None)


def _run(arg, value):
    puzzle = make_puzzle(_play["number"])
    if _free_tiles(puzzle):
        return False
    result = build_city(puzzle, _play["placed"])
    built = ", ".join(f"{p} x{result['built'].count(p)}" for p in PLANTS if p in result["built"]) or "nothing"
    text = f"The builder bought {built}: {result['power']} power, smoke {result['smoke']}, {result['left']} left over."
    if solved(puzzle, result):
        book_set(f"tiles:{_play['number']}", 1)
        text += " Goal reached!"
    else:
        text += " Not yet: move the words and run it again."
    _play["result"] = text
    return True


panel("tiles-panel", "deck-play", "Rule tiles", tiles_body,
      actions={"tiles-open": _open_action, "tiles-take": _take, "tiles-put": _put, "tiles-run": _run,
               "tiles-clear": lambda arg, value: _open(_play["number"])})
