"""R4-PS-30: a pen-pal planet. A finished system makes a postcard code; a friend adds it and their world appears as a
distant trading partner that sends one small gift each visit. No server, no chat: the code holds a name and a world."""

from sol_breakit import lab_open
from sol_econ import update_resource_display
from sol_ft import field, home_world, refuse, state, view, world_open
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS, planet_state

GIFT = 40
NAME_MAX = 12
WORLDS = list(PLANETS)

_visit = {"opened": False}


def clean_name(text):
    return " ".join("".join(c for c in str(text) if c.isascii() and (c.isalnum() or c == " ")).split())[:NAME_MAX].strip()


def _check(name, index):
    return sum((i + 3) * ord(c) for i, c in enumerate(f"{name.upper()}/{index}")) % 997


def postcard(name, index):
    name = clean_name(name).upper() or "FRIEND"
    return f"PAL-{name.replace(' ', '_')}-{index}-{_check(name, index)}"


def read_postcard(code):
    """(name, world) or None."""
    parts = str(code).strip().upper().split("-")
    if len(parts) != 4 or parts[0] != "PAL" or not parts[2].isdigit() or not parts[3].isdigit():
        return None
    name, index = clean_name(parts[1].replace("_", " ")).upper(), int(parts[2])
    if not name or index >= len(WORLDS) or int(parts[3]) != _check(name, index):
        return None
    return name, WORLDS[index]


def _clean(value):
    ok = (isinstance(value, list) and len(value) == 2 and value[1] in PLANETS and isinstance(value[0], str)
          and value[0] and clean_name(value[0]) == value[0])
    return list(value) if ok else None


field("penpal", list, _clean)

_card = {"code": ""}


def _write(text):
    """"index:name" from the page."""
    index, _, name = text.partition(":")
    if not lab_open():
        return refuse("A postcard is sent from a finished system.")
    if not index.isdigit() or int(index) >= len(WORLDS):
        return refuse("Pick a world.")
    _card["code"] = postcard(name, int(index))
    return "Postcard written. Send the code to a friend."


def _add(code):
    read = read_postcard(code)
    if read is None:
        return refuse("That code does not read. Check every character.")
    state["penpal"] = [read[0], read[1]]
    return f"{read[0]} is now your pen pal."


def _forget(_text):
    state["penpal"] = []
    return "Pen pal removed."


def _gift(_text):
    if not state["penpal"] or _visit["opened"]:
        return refuse("No parcel waiting.")
    name, world = state["penpal"]
    home = world if world_open(world) else home_world()
    planet_state[home]["resource_count"] += GIFT
    _visit["opened"] = True
    update_resource_display(home)
    return f"A parcel from {name}: +{GIFT} {PLANETS[home]['resource_name']}."


def _pal_data():
    pal = state["penpal"]
    return {
        "finished": lab_open(), "code": _card["code"],
        "worlds": [PLANET_DISPLAY_NAMES.get(w, w) for w in WORLDS],
        "pal": {"name": pal[0], "world": PLANET_DISPLAY_NAMES.get(pal[1], pal[1])} if pal else None,
        "waiting": bool(pal) and not _visit["opened"], "gift": GIFT,
    }


view("penpal", _pal_data, write=_write, add=_add, forget=_forget, gift=_gift)
