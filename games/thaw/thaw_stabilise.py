"""GG-10: sensor routing, the untimed stabilise puzzle. Optional (off by default), chosen before round 1. When a managed
region first goes critical a "route the sensors" puzzle waits at the station desk: lay cable on a 5x5 map until every sensor
is joined to the station. Solving it by hand gives that region a short dampening bonus; "Solve it for me" lays a plain
shortest-route plan for a slightly shorter bonus, and ignoring it costs nothing, so the sim is never gated. Nothing is
timed and the layout is a fixed function of (region, round): no luck. A run that uses it is unranked."""

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_events import add_note, event_roll
from thaw_model import region, region_b, region_c, region_d
from thaw_rules import (
    STABILISE_AUTO_ROUNDS, STABILISE_BLOCKED, STABILISE_BONUS, STABILISE_HAND_ROUNDS, STABILISE_MAX_OPEN,
    STABILISE_MIN_PAR, STABILISE_SIZE, STABILISE_STATION,
)
from thaw_sciencelog import _log_action

_REGIONS = {"A": region, "B": region_b, "C": region_c}
_CELLS = STABILISE_SIZE * STABILISE_SIZE
_cursor = [STABILISE_STATION]  # the cell that holds the one keyboard tab stop (changed in place)


def new_stabilise(on=False):
    return {"on": bool(on), "open": [], "hand": 0, "auto": 0, "tidy": 0}


def sensor_count(round_number):
    """How many sensors the puzzle has: 3, then 4 from round 12 and 5 from round 24 (the 'N' of route N sensors)."""
    return 3 + (1 if round_number >= 12 else 0) + (1 if round_number >= 24 else 0)


def _neighbours(i):
    r, c = divmod(i, STABILISE_SIZE)
    out = []
    if r > 0:
        out.append(i - STABILISE_SIZE)
    if c > 0:
        out.append(i - 1)
    if c < STABILISE_SIZE - 1:
        out.append(i + 1)
    if r < STABILISE_SIZE - 1:
        out.append(i + STABILISE_SIZE)
    return out


def _reachable(start, passable):
    seen, todo = {start}, [start]
    while todo:
        for n in _neighbours(todo.pop()):
            if n in passable and n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


def _pick(salt, round_number, taken):
    """The first free cell at or after the one a fixed roll names."""
    i = int(event_roll(salt, round_number) * _CELLS) % _CELLS
    while i in taken:
        i = (i + 1) % _CELLS
    return i


def make_puzzle(label, round_number):
    """{"station", "sensors" (sorted), "blocked" (sorted)} for one (region, round). Every sensor can reach the station."""
    count = sensor_count(round_number)
    for attempt in range(40):
        taken = {STABILISE_STATION}
        sensors = []
        for k in range(count):
            cell = _pick(f"stab-s{k}-{label}-{attempt}", round_number, taken)
            taken.add(cell)
            sensors.append(cell)
        blocked = []
        if attempt < 39:  # the last attempt has an open map, so a layout always exists
            for k in range(STABILISE_BLOCKED):
                cell = _pick(f"stab-b{k}-{label}-{attempt}", round_number, taken)
                taken.add(cell)
                blocked.append(cell)
        passable = set(range(_CELLS)) - set(blocked)
        reach = _reachable(STABILISE_STATION, passable)
        puzzle = {"station": STABILISE_STATION, "sensors": sorted(sensors), "blocked": sorted(blocked)}
        # fair: every sensor can be reached, and it is not solved already or by one or two pieces of cable
        if all(s in reach for s in sensors) and par(puzzle) >= STABILISE_MIN_PAR:
            return puzzle
    return {"station": STABILISE_STATION, "sensors": sorted(sensors), "blocked": []}  # unreachable in practice


def free_cells(puzzle):
    fixed = {puzzle["station"], *puzzle["sensors"], *puzzle["blocked"]}
    return [i for i in range(_CELLS) if i not in fixed]


def connected_sensors(puzzle, cells):
    """The sensors joined to the station through laid cable (sensors themselves also carry the signal)."""
    live = {puzzle["station"], *puzzle["sensors"], *cells}
    net = _reachable(puzzle["station"], live)
    return [s for s in puzzle["sensors"] if s in net]


def is_solved(puzzle, cells):
    return len(connected_sensors(puzzle, cells)) == len(puzzle["sensors"])


def par_solution(puzzle):
    """A plain shortest-route plan: join the sensor nearest the network, then the next nearest, and so on. Returns the
    sorted cells of cable it lays. The 'par' is its length, and it always solves the puzzle."""
    passable = set(range(_CELLS)) - set(puzzle["blocked"])
    network = {puzzle["station"]}
    laid = set()
    waiting = list(puzzle["sensors"])
    while waiting:
        best = None  # (length, sensor, path) of the shortest way from the network to a waiting sensor
        for sensor in waiting:
            frontier, parent, seen = [sensor], {sensor: None}, {sensor}
            found = None
            while frontier and found is None:
                nxt = []
                for cell in frontier:
                    for n in _neighbours(cell):
                        if n in seen or n not in passable:
                            continue
                        seen.add(n)
                        parent[n] = cell
                        if n in network:
                            found = n
                            break
                        nxt.append(n)
                    if found is not None:
                        break
                frontier = nxt
            if found is None:
                continue
            path, cell = [], parent[found]
            while cell is not None and cell != sensor:
                path.append(cell)
                cell = parent[cell]
            key = (len(path), sensor)
            if best is None or key < best[0]:
                best = (key, sensor, path)
        if best is None:
            break
        _key, sensor, path = best
        for cell in path:
            if cell not in puzzle["sensors"]:
                laid.add(cell)
            network.add(cell)
        network.add(sensor)
        waiting.remove(sensor)
        # a sensor sitting in the new cable's path is already joined
        waiting = [s for s in waiting if s not in network]
    return sorted(laid)


def par(puzzle):
    return len(par_solution(puzzle))


# ---------------------------------------------------------------------------------------------------------------------
# State and actions
# ---------------------------------------------------------------------------------------------------------------------
def _can_toggle():
    return not runstate.run_over and all(r.round_number == 1 for r in (region, region_b, region_c, region_d))


def can_toggle_stabilise():
    return _can_toggle()


def set_stabilise(on):
    if not _can_toggle():
        return False
    runstate.stabilise = new_stabilise(on)
    return True


def current_entry():
    s = runstate.stabilise
    return s["open"][0] if s["on"] and s["open"] else None


def offer_puzzles():
    """Called once per Advance Round after every region has advanced: a region that went critical this round gets a puzzle."""
    s = runstate.stabilise
    if not s["on"] or runstate.run_over:
        return
    for label, r in _REGIONS.items():
        if "critical" in r.round_events and r.stabilise_rounds_left == 0 and len(s["open"]) < STABILISE_MAX_OPEN \
                and all(e["region"] != label for e in s["open"]):
            s["open"].append({"region": label, "round": r.round_number, "cells": []})
            _log_action(label, "went critical: a sensor-routing puzzle is waiting at the station desk.")
            add_note(f"Region {label} went critical. A sensor-routing puzzle is waiting at the station desk.")


def _entry_puzzle(entry):
    return make_puzzle(entry["region"], entry["round"])


def toggle_cell(index):
    entry = current_entry()
    if entry is None or runstate.run_over or not isinstance(index, int):
        return False
    puzzle = _entry_puzzle(entry)
    if index not in free_cells(puzzle):
        return False
    cells = set(entry["cells"])
    cells.symmetric_difference_update({index})
    entry["cells"] = sorted(cells)
    _cursor[0] = index
    return True


def clear_cells():
    entry = current_entry()
    if entry is None or not entry["cells"]:
        return False
    entry["cells"] = []
    return True


def _give_buff(entry, rounds, how):
    r = _REGIONS[entry["region"]]
    r.stabilise_rounds_left = max(r.stabilise_rounds_left, rounds)
    s = runstate.stabilise
    s["open"].remove(entry)
    text = (
        f"the sensors were {how}: +{STABILISE_BONUS * 100:.0f}% dampening for the next {rounds} "
        f"round{'' if rounds == 1 else 's'}."
    )
    _log_action(entry["region"], text)
    add_note(f"Region {entry['region']}: {text}")


def finish_by_hand():
    entry = current_entry()
    if entry is None or runstate.run_over:
        return False
    puzzle = _entry_puzzle(entry)
    if not is_solved(puzzle, entry["cells"]):
        return False
    s = runstate.stabilise
    s["hand"] += 1
    if len(entry["cells"]) <= par(puzzle):
        s["tidy"] += 1
    _give_buff(entry, STABILISE_HAND_ROUNDS, "routed by hand")
    _cursor[0] = STABILISE_STATION
    return True


def solve_for_me():
    entry = current_entry()
    if entry is None or runstate.run_over:
        return False
    entry["cells"] = par_solution(_entry_puzzle(entry))
    runstate.stabilise["auto"] += 1
    _give_buff(entry, STABILISE_AUTO_ROUNDS, "routed for you")
    _cursor[0] = STABILISE_STATION
    return True


def dismiss_puzzle():
    entry = current_entry()
    if entry is None:
        return False
    runstate.stabilise["open"].remove(entry)
    _log_action(entry["region"], "the sensor-routing puzzle was set aside for now.")
    _cursor[0] = STABILISE_STATION
    return True


def move_cursor(key):
    """Arrow keys, Home and End move the one tab stop around the map. Returns the new cell, or None."""
    row, col = divmod(_cursor[0], STABILISE_SIZE)
    last = STABILISE_SIZE - 1
    if key == "ArrowUp":
        row = max(0, row - 1)
    elif key == "ArrowDown":
        row = min(last, row + 1)
    elif key == "ArrowLeft":
        col = max(0, col - 1)
    elif key == "ArrowRight":
        col = min(last, col + 1)
    elif key == "Home":
        col = 0
    elif key == "End":
        col = last
    else:
        return None
    _cursor[0] = row * STABILISE_SIZE + col
    return _cursor[0]


def handle_action(action):
    """`stab-cell:7`, `stab-finish`, `stab-auto`, `stab-clear`, `stab-dismiss`, `stabilise-toggle`. True when the game changed."""
    kind, _, value = str(action).partition(":")
    if kind == "stab-cell":
        return toggle_cell(int(value)) if value.isdigit() else False
    if kind == "stab-finish":
        return finish_by_hand()
    if kind == "stab-auto":
        return solve_for_me()
    if kind == "stab-clear":
        return clear_cells()
    if kind == "stab-dismiss":
        return dismiss_puzzle()
    if kind == "stabilise-toggle":
        return set_stabilise(not runstate.stabilise["on"])
    return False


# ---------------------------------------------------------------------------------------------------------------------
# What is drawn
# ---------------------------------------------------------------------------------------------------------------------
def _cell_html(i, puzzle, cells, joined):
    row, col = divmod(i, STABILISE_SIZE)
    where = f"Row {row + 1}, column {col + 1}"
    if i == puzzle["station"]:
        kind, glyph, word = "station", "S", "the station"
    elif i in puzzle["sensors"]:
        kind, glyph = "sensor", "\u25c9" if i in joined else "\u25cb"
        word = "sensor, connected" if i in joined else "sensor, not connected yet"
    elif i in puzzle["blocked"]:
        kind, glyph, word = "blocked", "\u25a6", "blocked ground, no cable"
    elif i in cells:
        kind, glyph, word = "cable", "+", "cable laid, press to remove"
    else:
        kind, glyph, word = "empty", "\u00b7", "empty, press to lay cable"
    fixed = kind in ("station", "sensor", "blocked")
    tab = "0" if i == _cursor[0] else "-1"
    attrs = 'aria-disabled="true" ' if fixed else f'data-action="stab-cell:{i}" aria-pressed="{"true" if kind == "cable" else "false"}" '
    if fixed:
        attrs += f'data-stab-cell="{i}" '
    return (
        f'<button type="button" class="sensor-cell sensor-cell--{kind}" {attrs}tabindex="{tab}" '
        f'aria-label="{where}: {word}">{glyph}</button>'
    )


def stabilise_stats_text():
    s = runstate.stabilise
    return f"Puzzles solved by hand: {s['hand']} (at or under par: {s['tidy']}). Solved for you: {s['auto']}."


def stabilise_desk_html():
    s = runstate.stabilise
    entry = current_entry()
    if entry is None:
        return ""
    puzzle = _entry_puzzle(entry)
    cells = entry["cells"]
    joined = connected_sensors(puzzle, cells)
    total = len(puzzle["sensors"])
    solved = len(joined) == total
    waiting = len(s["open"]) - 1
    grid = "".join(_cell_html(i, puzzle, cells, joined) for i in range(_CELLS))
    status = (
        f"{len(joined)} of {total} sensors connected, {len(cells)} cable piece{'' if len(cells) == 1 else 's'} laid "
        f"(par {par(puzzle)})."
    )
    status += " All sensors are connected: press Finish." if solved else ""
    more = f" {waiting} more puzzle{'' if waiting == 1 else 's'} waiting after this one." if waiting else ""
    finish = (
        f'<button type="button" id="desk-stab-finish" class="secondary" data-action="stab-finish"'
        f'{"" if solved else " disabled"}>Finish (+{STABILISE_BONUS * 100:.0f}% dampening for {STABILISE_HAND_ROUNDS} rounds)</button>'
    )
    return (
        f'<div class="desk-card desk-stabilise"><p class="meter-label">Route the sensors: Region {entry["region"]}</p>'
        f'<p class="comparison-message">Region {entry["region"]} has gone critical. Lay cable (press an empty square) so '
        f'all {total} sensors join the station S. There is no timer and nothing is lost by waiting or passing. '
        f'{_escape(more)}</p>'
        f'<div class="sensor-grid" role="group" aria-label="Sensor map, 5 by 5. Arrow keys move, Enter lays or removes cable.">{grid}</div>'
        f'<p class="comparison-message" role="status">{_escape(status)}</p>'
        f'<div class="policy-stance-buttons">{finish}'
        f'<button type="button" id="desk-stab-auto" class="secondary" data-action="stab-auto">Solve it for me '
        f'(+{STABILISE_BONUS * 100:.0f}% for {STABILISE_AUTO_ROUNDS} rounds)</button>'
        '<button type="button" id="desk-stab-clear" class="secondary" data-action="stab-clear">Clear cable</button>'
        '<button type="button" id="desk-stab-dismiss" class="secondary" data-action="stab-dismiss">Not now</button>'
        '</div></div>'
    )


def stabilise_setup_text():
    s = runstate.stabilise
    if not s["on"]:
        return (
            f"Off. Switch it on before round 1 to get a sensor-routing puzzle when a region goes critical: lay cable so "
            f"every sensor joins the station and that region gets {STABILISE_BONUS * 100:.0f}% more dampening for "
            f"{STABILISE_HAND_ROUNDS} rounds. It is untimed, can be solved for you or passed at no cost, and makes the run unranked."
        )
    return "On. " + stabilise_stats_text()


# ---------------------------------------------------------------------------------------------------------------------
# Save: written only while the mode is on; every field checked on load.
# ---------------------------------------------------------------------------------------------------------------------
def _int(value, low, high):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def clean_stabilise(raw):
    if not isinstance(raw, dict) or raw.get("on") is not True or not isinstance(raw.get("open", []), list):
        return None
    for key in ("hand", "auto", "tidy"):
        if not _int(raw.get(key, 0), 0, 1000000):
            return None
    opened = []
    for entry in raw.get("open", []):
        if not (
            isinstance(entry, dict) and isinstance(entry.get("region"), str) and entry["region"] in _REGIONS and _int(entry.get("round"), 1, 1000000)
            and isinstance(entry.get("cells"), list)
        ):
            return None
        puzzle = make_puzzle(entry["region"], entry["round"])
        allowed = set(free_cells(puzzle))
        cells = entry["cells"]
        if not all(_int(c, 0, _CELLS - 1) and c in allowed for c in cells) or len(set(cells)) != len(cells):
            return None
        opened.append({"region": entry["region"], "round": entry["round"], "cells": sorted(cells)})
    if len(opened) > STABILISE_MAX_OPEN or len({e["region"] for e in opened}) != len(opened):
        return None
    return {"on": True, "open": opened, "hand": raw.get("hand", 0), "auto": raw.get("auto", 0), "tidy": raw.get("tidy", 0)}


def export_stabilise_state(state):
    s = runstate.stabilise
    if s["on"]:
        state["stabilise"] = {**s, "open": [{**e, "cells": list(e["cells"])} for e in s["open"]]}


def import_stabilise_state(data, problems):
    clean = clean_stabilise(data.get("stabilise"))
    runstate.stabilise = clean or new_stabilise()
    if "stabilise" in data and clean is None:
        problems.append("sensor routing")
    _cursor[0] = STABILISE_STATION
