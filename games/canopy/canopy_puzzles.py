"""The puzzle activities: the dying plot, grove panels, the carbon balance and forest anomalies. Every puzzle is made
from a number, so it is the same every time; nothing is timed and a wrong answer costs nothing."""

import json

import canopy_runstate as runstate
from canopy_helpers import _gb_hash, plot_coordinate_label
from canopy_journal import grove_add, grove_count, grove_get, grove_set
from canopy_plot import BALANCE_BOOST_TICKS
from canopy_rules import ACCRUING_STATES

# --- R4-PC-17: the mystery of the dying plot -------------------------------------------------------------------------
SAMPLES = ("soil", "camera", "water")
SAMPLE_LABEL = {"soil": "Soil sample", "camera": "Camera trap", "water": "Water sample"}
CAUSES = {
    "drought": ("Drought", {"soil": "hard", "camera": "deer", "water": "low"},
                "Not enough water: the ground sets hard, the stream runs low and thirsty animals wander through."),
    "flooded": ("Waterlogged roots", {"soil": "wet", "camera": "frogs", "water": "high"},
                "Too much water: the ground stays sodden, the water stands high and frogs move in."),
    "beetles": ("Bark beetles", {"soil": "dust", "camera": "woodpecker", "water": "clear"},
                "Beetles under the bark: fine wood dust gathers at the foot and a woodpecker works the same trunk."),
    "browsing": ("Too many deer", {"soil": "churned", "camera": "deer", "water": "clear"},
                 "Browsing: the ground is churned by hooves and young shoots are eaten; the water is untouched."),
    "compaction": ("Packed soil", {"soil": "hard", "camera": "vehicle", "water": "puddled"},
                   "Wheels have packed the ground: it is hard, and rain sits on top instead of soaking in."),
    "runoff": ("Dirty run-off", {"soil": "wet", "camera": "vehicle", "water": "cloudy"},
               "Something washes in from outside: the ground is wet, the water cloudy, and traffic passes by."),
}
CLUE_TEXT = {
    "soil": {"hard": "The trowel barely goes in: the soil is hard as brick.", "wet": "The soil is sodden and smells sour.",
             "dust": "The soil looks normal, but fine wood dust lies at the foot of the trunk.",
             "churned": "The surface is churned up and printed with small cloven tracks."},
    "camera": {"deer": "The camera shows deer, again and again.", "frogs": "The camera shows frogs where there were none.",
               "woodpecker": "A woodpecker hammers the same trunk in every frame.",
               "vehicle": "The camera catches wheels passing the plot."},
    "water": {"low": "The stream beside the plot is down to a trickle.", "high": "Water stands almost up to the roots.",
              "clear": "The water is clear and at its usual level.", "puddled": "Rain sits in puddles that will not drain.",
              "cloudy": "The water is cloudy, with a thin film on it."},
}


def mystery_cause(case):
    ids = sorted(CAUSES)
    return ids[_gb_hash(7717, case) % len(ids)]


def _mystery_state():
    state = grove_get("mystery", {})
    case = state.get("case") if type(state.get("case")) is int and state.get("case") > 0 else 1
    checked = [s for s in state.get("checked", []) if isinstance(s, str) and s in SAMPLES] if isinstance(state.get("checked"), list) else []
    wrong = [c for c in state.get("wrong", []) if isinstance(c, str) and c in CAUSES] if isinstance(state.get("wrong"), list) else []
    return {"case": case, "checked": checked, "wrong": wrong, "solved": state.get("solved") is True}


def mystery_json():
    state = _mystery_state()
    cause = mystery_cause(state["case"])
    signature = CAUSES[cause][1]
    return json.dumps({
        "case": state["case"], "solved": state["solved"], "wrong": state["wrong"],
        "answer": CAUSES[cause][0] if state["solved"] else None,
        "samples": [{"id": s, "label": SAMPLE_LABEL[s], "text": CLUE_TEXT[s][signature[s]] if s in state["checked"] else None}
                    for s in SAMPLES],
        "causes": [{"id": c, "name": CAUSES[c][0], "note": CAUSES[c][2]} for c in sorted(CAUSES)],
        "solved_total": grove_get("mysteries_solved", 0), "causes_found": len(grove_get("causes_found", [])),
        "causes_total": len(CAUSES),
    })


def mystery_check(sample):
    state = _mystery_state()
    if sample not in SAMPLES or state["solved"] or sample in state["checked"]:
        return False
    state["checked"].append(sample)
    grove_set("mystery", state)
    return True


def mystery_answer(cause):
    """True when the named cause is right. A wrong one is only struck off."""
    state = _mystery_state()
    if cause not in CAUSES or state["solved"] or not state["checked"]:
        return False
    if cause != mystery_cause(state["case"]):
        if cause not in state["wrong"]:
            state["wrong"].append(cause)
        grove_set("mystery", state)
        return False
    state["solved"] = True
    grove_set("mystery", state)
    grove_count("mysteries_solved")
    grove_add("causes_found", cause)
    return True


def mystery_next():
    state = _mystery_state()
    grove_set("mystery", {"case": state["case"] + 1, "checked": [], "wrong": [], "solved": False})
    return state["case"] + 1


# --- R4-PC-18: grove panels ------------------------------------------------------------------------------------------
# A tree line is drawn along the paths of a small stone grid, from the bottom-left corner to the top-right one.
# Panel: (width, height, dot points it must pass, {cell: edges of that cell the line uses}, {cell: stone colour that
# the line must keep apart}, one solution). Points are numbered row by row, (width+1) to a row.
PANELS = (
    (2, 2, (0, 8), {}, {}, (6, 3, 0, 1, 4, 7, 8, 5, 2)),
    (2, 2, (5,), {2: 1, 1: 1}, {}, (6, 7, 8, 5, 2)),
    (3, 3, (0, 6, 7, 15), {}, {}, (12, 13, 9, 8, 4, 0, 1, 5, 6, 10, 14, 15, 11, 7, 3)),
    (3, 3, (0,), {5: 0, 1: 3, 6: 3}, {}, (12, 13, 9, 8, 4, 0, 1, 5, 6, 2, 3)),
    (3, 3, (), {}, {3: "l", 6: "d", 8: "d", 1: "l", 0: "d"}, (12, 13, 14, 15, 11, 7, 6, 10, 9, 8, 4, 5, 1, 2, 3)),
    (3, 3, (4, 14), {1: 0, 6: 1}, {}, (12, 8, 4, 5, 9, 10, 14, 15, 11, 7, 3)),
    (3, 3, (), {6: 3, 5: 0}, {1: "l", 4: "d", 0: "l", 2: "d"}, (12, 13, 9, 8, 4, 5, 6, 2, 3)),
    (4, 3, (13, 16), {8: 3, 7: 0, 2: 2, 1: 1}, {}, (15, 10, 11, 16, 17, 18, 13, 12, 7, 2, 3, 4)),
    (4, 3, (9,), {}, {3: "d", 5: "l", 8: "l", 2: "l", 9: "d", 11: "l"}, (15, 16, 11, 12, 17, 18, 19, 14, 9, 8, 3, 4)),
    (4, 4, (13, 17, 21), {7: 2, 6: 0, 10: 1, 11: 3}, {}, (20, 21, 16, 17, 22, 23, 24, 19, 18, 13, 14, 9, 4)),
    (4, 4, (), {2: 3, 12: 1, 0: 3, 4: 1}, {10: "d", 14: "l", 1: "d", 8: "d", 15: "l"},
     (20, 15, 10, 5, 0, 1, 6, 7, 2, 3, 8, 13, 18, 17, 22, 23, 24, 19, 14, 9, 4)),
    (4, 4, (12, 14), {13: 3, 4: 1, 2: 0}, {9: "d", 11: "l", 5: "d", 0: "l"},
     (20, 21, 22, 17, 16, 11, 6, 7, 12, 13, 18, 23, 24, 19, 14, 9, 4)),
)
PANEL_GIFTS = (
    "Stone lantern", "Carved bench", "Moss rug", "Heron weathervane", "Acorn jar", "Fern frame",
    "Wren clock", "Slate shelf", "Willow basket", "Fox cushion", "Map of the grove", "Window of leaves",
)


def panel_start(panel):
    return panel[1] * (panel[0] + 1)


def panel_end(panel):
    return panel[0]


def _points_adjacent(width, a, b):
    ax, ay, bx, by = a % (width + 1), a // (width + 1), b % (width + 1), b // (width + 1)
    return abs(ax - bx) + abs(ay - by) == 1


def _line_edges(path):
    return {frozenset(pair) for pair in zip(path, path[1:])}


def panel_regions(width, height, path):
    """The region number of each cell once the line has divided the stone."""
    edges, row = _line_edges(path), width + 1
    region, count = [None] * (width * height), 0
    for first in range(width * height):
        if region[first] is not None:
            continue
        region[first], stack = count, [first]
        while stack:
            cell = stack.pop()
            x, y = cell % width, cell // width
            corner = y * row + x
            sides = ((x + 1, y, (corner + 1, corner + 1 + row)), (x - 1, y, (corner, corner + row)),
                     (x, y + 1, (corner + row, corner + row + 1)), (x, y - 1, (corner, corner + 1)))
            for nx, ny, edge in sides:
                if 0 <= nx < width and 0 <= ny < height and region[ny * width + nx] is None and frozenset(edge) not in edges:
                    region[ny * width + nx] = count
                    stack.append(ny * width + nx)
        count += 1
    return region


def panel_faults(panel, path):
    """What is still wrong with a finished line, in words ([] means solved)."""
    width, height, dots, counts, stones, _solution = panel
    faults = []
    if not path or path[0] != panel_start(panel) or path[-1] != panel_end(panel):
        faults.append("The line has not reached the gate yet.")
    missed = len([d for d in dots if d not in path])
    if missed:
        faults.append(f"{missed} seed{'s' if missed != 1 else ''} not passed.")
    edges, row = _line_edges(path), width + 1
    wrong = 0
    for cell, want in counts.items():
        a = (cell // width) * row + cell % width
        sides = ((a, a + 1), (a, a + row), (a + 1, a + 1 + row), (a + row, a + row + 1))
        wrong += sum(frozenset(side) in edges for side in sides) != want
    if wrong:
        faults.append(f"{wrong} number{'s' if wrong != 1 else ''} not matched.")
    if stones:
        region, seen = panel_regions(width, height, path), {}
        if any(seen.setdefault(region[cell], colour) != colour for cell, colour in stones.items()):
            faults.append("Light and dark stones still share a patch.")
    return faults


def panels_solved():
    return [n for n in grove_get("panels_solved", []) if type(n) is int and 0 <= n < len(PANELS)]


def _panel_state():
    state = grove_get("panel", {})
    index = state.get("index") if type(state.get("index")) is int and 0 <= state.get("index") < len(PANELS) else 0
    panel = PANELS[index]
    path = state.get("path")
    ok = isinstance(path, list) and path and path[0] == panel_start(panel) and len(set(map(str, path))) == len(path)
    ok = ok and all(type(p) is int and 0 <= p < (panel[0] + 1) * (panel[1] + 1) for p in path)
    ok = ok and all(_points_adjacent(panel[0], a, b) for a, b in zip(path, path[1:]))
    return index, list(path) if ok else [panel_start(panel)]


def panel_json():
    index, path = _panel_state()
    width, height, dots, counts, stones, _solution = PANELS[index]
    done = path[-1] == panel_end(PANELS[index])
    solved = panels_solved()
    return json.dumps({
        "index": index, "count": len(PANELS), "width": width, "height": height, "dots": list(dots),
        "counts": counts, "stones": stones, "path": path, "start": panel_start(PANELS[index]),
        "end": panel_end(PANELS[index]), "faults": panel_faults(PANELS[index], path) if done else [],
        "solved": index in solved, "solved_total": len(solved), "gift": PANEL_GIFTS[index],
    })


def panel_step(point):
    """Extends the line to a neighbouring point, or takes the last step back. Reaching the gate checks the line."""
    index, path = _panel_state()
    panel = PANELS[index]
    if type(point) is not int:
        return False
    if len(path) > 1 and point == path[-2]:
        path.pop()
    elif (path[-1] != panel_end(panel) and 0 <= point < (panel[0] + 1) * (panel[1] + 1) and point not in path
          and _points_adjacent(panel[0], path[-1], point)):
        path.append(point)
    else:
        return False
    grove_set("panel", {"index": index, "path": path})
    if path[-1] == panel_end(panel) and not panel_faults(panel, path):
        grove_add("panels_solved", index)
    return True


def panel_move(direction):
    """Arrow keys: a step "up", "down", "left" or "right" from the head of the line."""
    index, path = _panel_state()
    width = PANELS[index][0]
    x, y = path[-1] % (width + 1), path[-1] // (width + 1)
    dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(direction, (0, 0))
    nx, ny = x + dx, y + dy
    if (dx, dy) == (0, 0) or not (0 <= nx <= width and 0 <= ny <= PANELS[index][1]):
        return False
    return panel_step(ny * (width + 1) + nx)


def panel_restart():
    index, _path = _panel_state()
    grove_set("panel", {"index": index, "path": [panel_start(PANELS[index])]})


def panel_open(index):
    if type(index) is not int or not 0 <= index < len(PANELS):
        return False
    grove_set("panel", {"index": index, "path": [panel_start(PANELS[index])]})
    return True


# --- R4-PC-21: the carbon balance -------------------------------------------------------------------------------------
# Two kinds of round take turns. "flows": pick the things a plot gives out or keeps so they add up to what it takes in
# (game units). "equation": balance photosynthesis or its reverse, respiration
# (6 CO2 + 6 H2O <-> C6H12O6 + 6 O2; source: https://en.wikipedia.org/wiki/Photosynthesis, read 2026-12-25).
FLOW_NAMES = ("Wood growth", "Leaf breathing", "Root breathing", "Fallen leaves", "Soil life", "Seeds and fruit")


def _flow_round(number):
    for attempt in range(200):
        cards = []
        for i in range(len(FLOW_NAMES)):
            value = 2 + _gb_hash(2121, number, attempt, i) % 18
            while value in cards:
                value = 2 + (value - 1) % 18
            cards.append(value)
        picks = sorted({_gb_hash(2122, number, attempt, i) % len(cards) for i in range(5)})[:3]
        if len(picks) < 3:
            continue
        target = sum(cards[i] for i in picks)
        matches = [mask for mask in range(1, 1 << len(cards)) if sum(c for i, c in enumerate(cards) if mask >> i & 1) == target]
        if len(matches) == 1:
            return cards, target, picks
    raise ValueError("no fair round")  # unreachable: a test tries the first 200 rounds


def balance_round(number):
    if number % 2:
        cards, target, picks = _flow_round(number)
        return {"kind": "flows", "cards": [{"name": n, "value": v} for n, v in zip(FLOW_NAMES, cards)], "target": target, "answer": picks}
    sugar = 1 + (number // 2 - 1) % 3
    reverse = number % 4 == 0
    return {"kind": "equation", "sugar": sugar, "reverse": reverse, "answer": {"co2": 6 * sugar, "water": 6 * sugar, "oxygen": 6 * sugar}}


def _balance_number():
    return grove_get("balance_round", 1) if grove_get("balance_round", 1) > 0 else 1


def balance_json():
    number = _balance_number()
    data = balance_round(number)
    data.pop("answer")
    return json.dumps(dict(data, round=number, solved=grove_get("balances", 0), boost_ticks=BALANCE_BOOST_TICKS,
                           done=grove_get("balance_done", False)))


def _boost_target():
    standing = [p for p in runstate.plots if not p.blocked and p.state in ACCRUING_STATES]
    if not standing:
        return None
    selected = runstate.selected_index
    if selected is not None and runstate.plots[selected] in standing:
        return runstate.plots[selected]
    return max(standing, key=lambda p: p.ticks_intact)


def balance_check(answer_json):
    """Checks an answer ("[0,2,4]" for flows, {"co2": 6, ...} for an equation). A right one boosts a plot."""
    number = _balance_number()
    data = balance_round(number)
    if grove_get("balance_done", False):
        return json.dumps({"ok": False, "text": "Already balanced. Take the next one."})
    try:
        answer = json.loads(answer_json)
        if data["kind"] == "flows":
            picks = sorted({i for i in answer if type(i) is int and 0 <= i < len(data["cards"])})
            total = sum(data["cards"][i]["value"] for i in picks)
            right = total == data["target"]
            text = f"That adds to {total}; the plot takes in {data['target']}."
        else:
            off = [name for name, key in (("carbon dioxide", "co2"), ("water", "water"), ("oxygen", "oxygen"))
                   if answer.get(key) != data["answer"][key]]
            right = not off
            text = "Atoms do not match yet: check " + ", ".join(off) + "." if off else ""
    except (ValueError, TypeError, AttributeError, KeyError):
        return json.dumps({"ok": False, "text": "Choose your numbers first."})
    if not right:
        return json.dumps({"ok": False, "text": text})
    grove_set("balance_done", True)
    grove_count("balances")
    plot = _boost_target()
    if plot is None:
        return json.dumps({"ok": True, "text": "Balanced. Replant something for the next boost to reach."})
    plot.boost_ticks = BALANCE_BOOST_TICKS
    return json.dumps({"ok": True, "text": f"Balanced. Plot {plot_coordinate_label(plot.index)} grows half as fast again for a while."})


def balance_next():
    grove_set("balance_round", _balance_number() + 1)
    grove_set("balance_done", False)


# --- R4-PC-29: forest anomalies ---------------------------------------------------------------------------------------
# Two pictures of one plot: "Before" and "Now", with exactly one change. Items sit in twelve places (4 across, 3 down).
SCENE_PLACES = 12
SCENE_KINDS = ("pine", "oak", "bush", "rock", "mushroom", "stump", "flower", "lantern")
ANOMALY_TYPES = {
    "missing": "Something is gone",
    "added": "Something new has appeared",
    "changed": "Something has become something else",
    "tint": "Something has changed colour",
    "flipped": "Something is upside down",
    "eyes": "Something is looking back",
}


def anomaly_scene(number):
    """(before, now, place of the change, kind of change). A scene is a list of places holding None or an item."""
    before = [None] * SCENE_PLACES
    for place in range(SCENE_PLACES):
        roll = _gb_hash(2901, number, place)
        if roll % 4:
            before[place] = {"kind": SCENE_KINDS[(roll >> 8) % len(SCENE_KINDS)], "tint": (roll >> 16) % 2, "flipped": False, "eyes": False}
    kinds = sorted(ANOMALY_TYPES)
    change = kinds[_gb_hash(2902, number) % len(kinds)]
    filled = [i for i, item in enumerate(before) if item]
    empty = [i for i, item in enumerate(before) if not item]
    if change == "added" and not empty:
        change = "missing"
    if change != "added" and not filled:
        change = "added"
    pool = empty if change == "added" else filled
    place = pool[_gb_hash(2903, number) % len(pool)]
    now = [dict(item) if item else None for item in before]
    if change == "added":
        now[place] = {"kind": SCENE_KINDS[_gb_hash(2904, number) % len(SCENE_KINDS)], "tint": 0, "flipped": False, "eyes": False}
    elif change == "missing":
        now[place] = None
    elif change == "changed":
        index = SCENE_KINDS.index(now[place]["kind"])
        now[place]["kind"] = SCENE_KINDS[(index + 1 + _gb_hash(2905, number) % (len(SCENE_KINDS) - 1)) % len(SCENE_KINDS)]
    elif change == "tint":
        now[place]["tint"] = 1 - now[place]["tint"]
    elif change == "flipped":
        now[place]["flipped"] = True
    else:
        now[place]["eyes"] = True
    return before, now, place, change


def _anomaly_state():
    state = grove_get("anomaly", {})
    number = state.get("number") if type(state.get("number")) is int and state.get("number") > 0 else 1
    tried = [p for p in state.get("tried", []) if type(p) is int] if isinstance(state.get("tried"), list) else []
    return {"number": number, "tried": tried, "found": state.get("found") is True}


def anomaly_json():
    state = _anomaly_state()
    before, now, place, change = anomaly_scene(state["number"])
    filed = grove_get("anomaly_types", [])
    return json.dumps({
        "number": state["number"], "before": before, "now": now, "tried": state["tried"], "found": state["found"],
        "place": place if state["found"] else None, "change": ANOMALY_TYPES[change] if state["found"] else None,
        "solved": grove_get("anomalies_found", 0),
        "catalogue": [{"name": label, "filed": key in filed} for key, label in ANOMALY_TYPES.items()],
    })


def anomaly_pick(place):
    state = _anomaly_state()
    if type(place) is not int or not 0 <= place < SCENE_PLACES or state["found"]:
        return False
    _before, _now, right, change = anomaly_scene(state["number"])
    if place != right:
        if place not in state["tried"]:
            state["tried"].append(place)
        grove_set("anomaly", state)
        return False
    state["found"] = True
    grove_set("anomaly", state)
    grove_count("anomalies_found")
    grove_add("anomaly_types", change)
    return True


def anomaly_next():
    grove_set("anomaly", {"number": _anomaly_state()["number"] + 1, "tried": [], "found": False})
