"""Arranging the room: things can be moved to any free cell of an eight by five grid, per character, and each has a line about how
it looks to whoever lives there. A thing that has never been moved stays in its usual place, so old homes look the same."""

import art
import day as planner
import runs
import shop
import world
from world import S, number

NOTES = {
    "curtains": "To {name} they mean the day can wait outside.",
    "lamp": "To {name} it is a small private sunrise, on request.",
    "mattress": "{name} still says goodnight to it, a little.",
    "kettle": "{name} hears it as someone else making a start.",
    "desklamp": "To {name} it says: one more page, then stop.",
    "bookshelf": "{name} knows which spine is which without looking.",
    "dogbed": "{name} is fairly sure the dog owns the whole room.",
    "record": "To {name} the crackle is the best track.",
    "blanket": "To {name} it is the warmest corner, folded up.",
    "mug": "{name} would know the chip on the handle anywhere.",
    "photo": "{name} looks at it on the way past, every time.",
    "cactus": "{name} is proud of it for asking so little.",
    "lights": "To {name} they make a weekday look like an occasion.",
    "bear": "{name} insists the bear is only there for decoration.",
    "calendar": "{name} likes that next month is still blank.",
    "plant": "{name} has named each new leaf, quietly.",
    "radio": "To {name} it is company that asks for nothing.",
    "teapot": "{name} thinks it pours better on Sundays.",
}
OWNER_NOTES = {
    ("juno", "calendar"): "Juno sees four plans and one honest gap.",
    ("juno", "lights"): "Juno put them up for a party and forgot to hold it.",
    ("teddy", "blanket"): "Teddy sees the best seat in the house, made portable.",
    ("teddy", "bear"): "Teddy has known this bear longer than anyone.",
    ("bram", "teapot"): "Bram warms it before the night shift, every time.",
    ("bram", "radio"): "To Bram it is the voice that is also awake at three.",
    ("ines", "plant"): "Ines grew it from a seed and will tell you so.",
    ("ines", "cactus"): "Ines considers it a very calm student.",
    ("mags", "radio"): "Mags knits in time with whatever is on.",
    ("mags", "teapot"): "Mags fills it before asking if you want any.",
}


def note_for(char, item, name):
    return OWNER_NOTES.get((char, item), NOTES[item].format(name=name))


def _load(data):
    if not isinstance(data, dict):
        return None
    out = {}
    for char, things in data.items():
        if char not in shop.DEFAULT_PLACED or not isinstance(things, dict):
            continue
        kept = {item: list(cell) for item, cell in things.items()
                if item in art.THINGS and item != "curtains" and isinstance(cell, list) and len(cell) == 2
                and number(cell[0], 0, art.COLS - 1) is not None and number(cell[1], 0, art.ROWS - 1) is not None}
        if kept:
            out[char] = kept
    return out


world.keep("spots", dict, _load)


def spots_of(char):
    return S["spots"].get(char, {})


def cells_of(char):
    """Where every standing thing is now, in grid cells."""
    out = {}
    for index, item in enumerate(shop.placed_for(char)):
        out[item] = tuple(spots_of(char).get(item, art.slot_cell(index)))
    return out


def move_item(req):
    char, _run = planner.active()
    item = req.get("id")
    col, row = number(req.get("col"), 0, art.COLS - 1), number(req.get("row"), 0, art.ROWS - 1)
    cells = cells_of(char)
    if item not in cells or item == "curtains":
        return False, "That is not standing in the room."
    if col is None or row is None:
        return False, "That is the edge of the room."
    if col in (3, 4) and row in (2, 3):
        return False, "%s is standing there." % runs.name_of(char)
    if any(other != item and cell == (col, row) for other, cell in cells.items()):
        return False, "Something is already there."
    S["spots"].setdefault(char, {})[item] = [col, row]
    return "Moved %s." % art.ITEM_NAMES[item]


def view_part(view, char, run):
    name = runs.name_of(char)
    notes = {item: note_for(char, item, name) for item in art.THINGS}
    if "room" not in S.get("want", ()):
        return
    person = runs.person(char)
    view["room"] = art.room(person["look"], name, shop.placed_for(char), pet=view["pet"], owned=S.get("owned", []),
                            mood=run["body"]["mood"], sky="winter" if S.get("season") == "winter" else "soft",
                            spots=spots_of(char), notes=notes)


ACTIONS = {"move_item": move_item}
