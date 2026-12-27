"""R4-PC-12: farmer partners. Three invented neighbours each ask for a tree line or hedgerow on their own land, say why
in their own words, and have a practice board with a plain checklist. Nothing here touches the forest, nothing is
timed and nothing is marked against you. Boards are kept in browser storage, never in a save."""

import json

from canopy_journal import grove_add, grove_get, grove_set

PLANTS = ("", "tree", "hedge")  # what a tap cycles through
PLANT_ICON = {"tree": "\U0001F333", "hedge": "\U0001F33F"}
# The square codes of a board. "open" squares can be planted; the others are part of the farm as it is.
SQUARES = {
    ".": ("grass", True), "w": ("wheat", True), "g": ("gate", True), "p": ("path", True),
    "t": ("water trough", False), "b": ("brook", False), "o": ("orchard", False), "f": ("your forest", False),
}
SQUARE_ICON = {"g": "\U0001F6A7", "t": "\U0001F6B0", "b": "\u2248", "o": "\U0001F34E", "f": "\U0001F332", "w": "\U0001F33E", "p": "\u2592"}

FARMERS = (
    {
        "id": "maren", "name": "Maren Voss", "land": "a sheep field below your forest",
        "request": "A tree line along the whole north edge.",
        "reason": "The north wind goes straight through my lambing field, and I want something between it and the ewes.",
        "rows": ("......", "......", "...t..", "......", "......"),
        "checks": ("north", "grazing", "trough"),
    },
    {
        "id": "tobiah", "name": "Tobiah Reed", "land": "a wheat field beside the brook",
        "request": "A hedgerow along the brook side, with the gate left open.",
        "reason": "Heavy rain carries my soil into the brook, so I want roots on that bank, but shade costs me wheat.",
        "rows": ("wwww.b", "wwww.b", "wwwwgb", "wwww.b", "wwww.b"),
        "checks": ("bank", "gate", "no_trees", "no_wheat"),
    },
    {
        "id": "ines", "name": "Ines Carvalho", "land": "a small orchard with bees",
        "request": "A green way from the orchard up to your forest.",
        "reason": "My bees go further when there is cover the whole way, and I would rather they fed on a hedge than from a jar.",
        "rows": ("ffffff", "....p.", "....p.", "oo..p.", "oo..p."),
        "checks": ("corridor", "flowers", "path"),
    },
)
FARM_IDS = tuple(farmer["id"] for farmer in FARMERS)
COLS = 6
PLANS_KEY = "farm_plans"  # browser storage (grove): {farmer id: {square: plant}}
SUITED_KEY = "farm_suited"  # farmers whose whole checklist has been met once


def _farmer(farm_id):
    return next((farmer for farmer in FARMERS if farmer["id"] == farm_id), None)


def _codes(farmer):
    return "".join(farmer["rows"])


def farm_plan(farm_id):
    """{square index: "tree" or "hedge"} for one farmer's board, checked against the board."""
    farmer, saved = _farmer(farm_id), grove_get(PLANS_KEY, {})
    raw = saved.get(farm_id) if isinstance(saved, dict) else None
    if farmer is None or not isinstance(raw, dict):
        return {}
    codes = _codes(farmer)
    return {int(key): plant for key, plant in raw.items()
            if str(key).isdecimal() and int(key) < len(codes) and SQUARES[codes[int(key)]][1]
            and isinstance(plant, str) and plant in PLANT_ICON}


def _store(farm_id, plan):
    saved = grove_get(PLANS_KEY, {})
    saved = dict(saved) if isinstance(saved, dict) else {}
    saved[farm_id] = {str(index): plant for index, plant in plan.items()}
    grove_set(PLANS_KEY, saved)


def _beside(index, total):
    row, col = divmod(index, COLS)
    return [r * COLS + c for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
            if 0 <= c < COLS and 0 <= r < total // COLS]


def _corridor(codes, plan):
    """True when planted squares join the orchard to the forest edge."""
    seen = [i for i in plan if any(codes[n] == "o" for n in _beside(i, len(codes)))]
    for index in seen:  # the list grows while it is walked
        if any(codes[n] == "f" for n in _beside(index, len(codes))):
            return True
        seen.extend(n for n in _beside(index, len(codes)) if n in plan and n not in seen)
    return False


def farm_checks(farm_id, plan=None):
    """[(line, met)] for one farmer's checklist."""
    farmer = _farmer(farm_id)
    if farmer is None:
        return []
    codes = _codes(farmer)
    plan = farm_plan(farm_id) if plan is None else plan
    out = []
    for check in farmer["checks"]:
        if check == "north":
            out.append(("A tree on every square of the north edge", all(plan.get(i) == "tree" for i in range(COLS))))
        elif check == "grazing":
            spare = sum(1 for i in plan if i >= COLS)
            out.append((f"Grass left for grazing: no more than 2 plants below the north edge ({spare} now)", spare <= 2))
        elif check == "trough":
            around = [n for i, code in enumerate(codes) if code == "t" for n in _beside(i, len(codes))]
            out.append(("The squares beside the water trough left clear", not any(i in plan for i in around)))
        elif check == "bank":
            bank = [i for i, code in enumerate(codes) if code == "." and i % COLS == COLS - 2]
            out.append(("Hedge along the whole brook bank, top to bottom", all(plan.get(i) == "hedge" for i in bank)))
        elif check == "gate":
            out.append(("The gate left clear for the tractor", not any(codes[i] == "g" for i in plan)))
        elif check == "no_trees":
            out.append(("No tall trees to shade the wheat", "tree" not in plan.values()))
        elif check == "no_wheat":
            out.append(("Nothing planted in the wheat", not any(codes[i] == "w" for i in plan)))
        elif check == "corridor":
            out.append(("An unbroken line of planting from the orchard to your forest", _corridor(codes, plan)))
        elif check == "flowers":
            hedges = sum(1 for plant in plan.values() if plant == "hedge")
            out.append((f"At least 3 squares of flowering hedge ({hedges} now)", hedges >= 3))
        elif check == "path":
            out.append(("The farm path left clear", not any(codes[i] == "p" for i in plan)))
    return out


def farm_tap(farm_id, index):
    """One tap on a square: empty, tree, hedge, empty. Returns False for a square that cannot be planted."""
    farmer = _farmer(farm_id)
    if farmer is None or not isinstance(index, int) or not 0 <= index < len(_codes(farmer)) or not SQUARES[_codes(farmer)[index]][1]:
        return False
    plan = farm_plan(farm_id)
    plant = PLANTS[(PLANTS.index(plan.get(index, "")) + 1) % len(PLANTS)]
    if plant:
        plan[index] = plant
    else:
        plan.pop(index, None)
    _store(farm_id, plan)
    # an empty board meets the "leave it clear" lines, so only a board with every line met counts
    if all(met for _line, met in farm_checks(farm_id, plan)):
        grove_add(SUITED_KEY, farm_id)
    return True


def farm_clear(farm_id):
    if _farmer(farm_id) is None:
        return False
    _store(farm_id, {})
    return True


def farmers_json():
    suited = grove_get(SUITED_KEY, [])
    suited = suited if isinstance(suited, list) else []
    out = []
    for farmer in FARMERS:
        plan, codes = farm_plan(farmer["id"]), _codes(farmer)
        squares = []
        for index, code in enumerate(codes):
            words, open_square = SQUARES[code]
            plant = plan.get(index, "")
            squares.append({
                "open": open_square, "plant": plant, "kind": words,
                "icon": PLANT_ICON.get(plant) or SQUARE_ICON.get(code, ""),
                "label": f"Row {index // COLS + 1}, square {index % COLS + 1}: {words}" + (f", {plant} planted" if plant else ""),
            })
        checks = farm_checks(farmer["id"], plan)
        out.append({
            "id": farmer["id"], "name": farmer["name"], "land": farmer["land"], "request": farmer["request"],
            "reason": farmer["reason"], "cols": COLS, "squares": squares,
            "checks": [{"text": line, "met": met} for line, met in checks],
            "met": all(met for _line, met in checks), "suited": farmer["id"] in suited,
        })
    return json.dumps({"farmers": out, "suited": sum(1 for farmer in out if farmer["suited"])})
