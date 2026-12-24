"""Derelict Garden -- the 60 plants: 40 real species (plants_real.py) and 20 made-up ship rarities (plants_ship.py).

Needs are codes: L light, W water, S soil, A air, D shade, N:<plant> next to it, Y:<plant> away from it. A plant with an N or Y need arrives in a pot: the
player chooses which empty bed it goes in."""

import plants_real
import plants_ship

SHELVES = (("herb", "Herbs"), ("leaf", "Salad leaves"), ("veg", "Vegetables and fruit"), ("flower", "Flowers"), ("rarity", "Ship rarities"))
SHELF_NAMES = dict(SHELVES)

# need letter -> (word, rule in plain words)
NEEDS = {
    "L": ("Light", "a lamp up to 2 squares away in a straight line, with no hull in between"),
    "W": ("Water", "a pipe on a square beside it (up, down, left or right)"),
    "S": ("Soil", "a soil bag on a square beside it"),
    "A": ("Air", "a vent anywhere in the same row or column"),
    "D": ("Shade", "a shade panel beside it, and no lamp light on it"),
    "N": ("Neighbour", "a bed beside it holding"),
    "Y": ("Space", "no bed beside it holding"),
}


def _build():
    out = []
    for row in plants_real.ROWS:
        pid, name, latin, author, key, family, order, shelf, needs, shape, colour = row
        fact = "GBIF places %s %s in the family %s, order %s." % (latin, author, family, order)
        if pid in plants_real.GBIF_NOTES:
            fact += " " + plants_real.GBIF_NOTES[pid]
        out.append({"id": pid, "name": name, "latin": latin, "gbif": key, "family": family, "order": order, "shelf": shelf,
                    "needs": tuple(needs.split()), "shape": shape, "colour": colour, "fact": fact,
                    "nasa": plants_real.NASA_NOTES.get(pid, ""), "real": True})
    for pid, name, needs, shape, colour, note in plants_ship.ROWS:
        out.append({"id": pid, "name": name, "latin": "", "gbif": None, "family": "", "order": "", "shelf": "rarity", "needs": tuple(needs.split()),
                    "shape": shape, "colour": colour, "fact": note + " (Made up: a ship-grown plant.)", "nasa": "", "real": False})
    return tuple(out)


ALL = _build()
BY_ID = {p["id"]: p for p in ALL}
TOTAL = len(ALL)


def is_pot(pid):
    return any(n[0] in "NY" for n in BY_ID[pid]["needs"])


def need_word(need):
    """The short label: "Light", "Next to Tomato", "Away from Pea"."""
    if need.startswith("N:"):
        return "Next to " + BY_ID[need[2:]]["name"]
    if need.startswith("Y:"):
        return "Away from " + BY_ID[need[2:]]["name"]
    return NEEDS[need][0]


def of_shelf(shelf):
    return [p["id"] for p in ALL if p["shelf"] == shelf]
