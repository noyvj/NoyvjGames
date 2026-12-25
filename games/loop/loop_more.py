"""R4-PL: the state the More to do panel (more.js) reads and the actions it can take. What it keeps of its own lives in
localStorage["loop-more-v1"] on this device; the chain's numbers are only read."""

import json

import loop_runstate as runstate
from loop_bridge import _window
from loop_crewrules import (
    CYCLES_PER_LEVEL, MAX_LEVEL, MAX_XP, ROBOTS, STATIONS, clean_store, level_for,
)
from loop_rules import CIRCULARITY_INVESTMENTS, EXTRACTION_COST_PER_UNIT

STORE_KEY = "loop-more-v1"


def _storage():
    return getattr(_window(), "localStorage", None)


def _load():
    try:
        raw = _storage().getItem(STORE_KEY)
        return clean_store(json.loads(str(raw)) if raw else {})
    except Exception:  # noqa: BLE001 -- storage may be blocked or hand-edited
        return clean_store({})


def _save(store):
    try:
        _storage().setItem(STORE_KEY, json.dumps(store))
    except Exception:  # noqa: BLE001 -- a nicety: losing it never breaks the game
        pass


def _answer(ok, text):
    return json.dumps({"ok": ok, "text": text})


def _credit_crew(store, chain):
    """Turns up new robots and gives the crew on duty their share of the cycles finished since last time."""
    for key, station, *_rest, needs in ROBOTS:
        if chain.circularity_investment[station] >= needs and key not in store["robots"]:
            store["robots"][key] = 0
            store["crew"].setdefault(station, key)
    cycles = chain.cycle_number - store["credited"]
    if cycles > 0:
        for station, key in store["crew"].items():
            if chain.circularity_investment[station] > 0:
                store["robots"][key] = min(MAX_XP, store["robots"].get(key, 0) + cycles)
    store["credited"] = chain.cycle_number


def _readout(chain, station):
    """The level 5 perk: what one more unit at this station is worth right now."""
    label = CIRCULARITY_INVESTMENTS[station]["label"]
    cost, each = chain.unit_cost(station), chain.supply_per_unit(station)
    text = f"{label}: {chain.circularity_investment[station]} owned. One more costs {cost:.0f} and supplies {each:g} a cycle."
    if chain.new_extraction_needed() > 0 and each > 0:
        saving = min(each, chain.new_extraction_needed()) * EXTRACTION_COST_PER_UNIT * chain.price_multiplier()
        text += f" It pays for itself in about {max(1, round(cost / saving + 0.499))} cycle(s)."
    else:
        text += " The loop is closed, so extra supply would be sold as surplus."
    return text


def _crew(store, chain):
    perks = {s for k, s, *_r in ROBOTS if level_for(store["robots"].get(k, 0)) >= MAX_LEVEL and k in store["robots"]}
    stations = []
    for station in STATIONS:
        robots = []
        for key, at, name, quirk, needs in ROBOTS:
            if at != station:
                continue
            found = key in store["robots"]
            xp = store["robots"].get(key, 0)
            robots.append({
                "id": key, "name": name, "quirk": quirk, "found": found, "needs": needs, "level": level_for(xp),
                "next": 0 if level_for(xp) >= MAX_LEVEL else CYCLES_PER_LEVEL - xp % CYCLES_PER_LEVEL,
                "on": store["crew"].get(station) == key,
            })
        stations.append({
            "id": station, "label": CIRCULARITY_INVESTMENTS[station]["label"], "robots": robots,
            "perk": _readout(chain, station) if station in perks else "",
        })
    levels = sum(level_for(xp) for xp in store["robots"].values())
    return {
        "stations": stations, "found": len(store["robots"]), "of": len(ROBOTS), "max": MAX_LEVEL,
        "percent": round(100 * levels / (len(ROBOTS) * MAX_LEVEL)),
    }


def crew_assign(key):
    store = _load()
    for robot, station, name, *_rest in ROBOTS:
        if robot == key and key in store["robots"]:
            with runstate.real_chain():
                _credit_crew(store, runstate.chain)  # what the old robot earned stays with it
            store["crew"][station] = key
            _save(store)
            return _answer(True, f"{name} is on duty.")
    return _answer(False, "That robot has not turned up yet.")


def more_state():
    """Everything the More to do panel shows, as one JSON string."""
    store = _load()
    before = json.dumps(store, sort_keys=True)
    with runstate.real_chain():
        _credit_crew(store, runstate.chain)
        data = {"crew": _crew(store, runstate.chain)}
    if json.dumps(store, sort_keys=True) != before:
        _save(store)
    return json.dumps(data)
