"""R4-PH: the state the More to do panel (more.js) reads and the actions it can take. Everything it keeps lives in
localStorage["herd-nature-v1"] on this device: nothing here touches the farm, a save or the numbers."""

import json

import herd_runstate as runstate
from herd_nature import (
    EFFORT, ROBOTS, animals_here, best_cut, clean_plan, clean_store, methane_cut, notebook_rows, visit_farms, visit_stars,
)
from herd_rules import MAX_PRESSURE
from herd_util import _read_local_storage_item, _write_local_storage_item

STORE_KEY = "herd-nature-v1"


def _load():
    try:
        return clean_store(json.loads(_read_local_storage_item(STORE_KEY) or "{}"))
    except ValueError:
        return clean_store({})


def _save(store):
    _write_local_storage_item(STORE_KEY, json.dumps(store))


def _real_farm():
    """True when the farm on screen is the player's own (not the practice sandbox or watch mode)."""
    return not (runstate.sandbox_active or runstate.watch_active)


def _snapshot():
    farm = runstate.farm
    bought = farm.decoupling_investment
    return {
        "herd": farm.herd_size, "round": farm.round_number, "certified": bool(farm.certified),
        "pivot": farm.plant_pivot_investment, "genetics": farm.genetics_active + len(farm.genetics_pending),
        "feed": bought.get("feed", 0), "caps": bought.get("caps", 0), "capture": bought.get("capture", 0),
        "levers": sum(bought.values()), "pressure": farm.pressure_fraction(), "ratio": farm.coupling_ratio(),
    }


def _note_farm(store):
    """Ticks any animal that has come back; returns the new ids."""
    if not _real_farm():
        return []
    round_number = runstate.farm.round_number
    if round_number == store["last_round"] + 1 and store["last_round"]:  # one round played: a part arrives
        store["parts"] += 1
        for key in store["robots"]:
            store["robots"][key] += 1
    store["last_round"] = round_number
    new = [a for a in animals_here(_snapshot()) if a not in store["animals"]]
    store["animals"] += new
    return new


def _officer(store):
    farms = visit_farms(store["visit"])
    return {
        "visit": store["visit"] + 1, "effort": EFFORT, "farms": farms,
        "helped": store["farms_helped"], "best_stars": store["best_stars"],
    }


def officer_send(plan_json):
    """One finished visit: the result, the best it could have been, and on to the next three farms."""
    store = _load()
    try:
        plan = clean_plan(json.loads(plan_json))
    except ValueError:
        plan = None
    if plan is None:
        return json.dumps({"ok": False, "text": f"Share all {EFFORT} points of effort first."})
    farms = visit_farms(store["visit"])
    cut, best = methane_cut(farms, plan), best_cut(farms)
    stars = visit_stars(cut, best)
    store["visit"] += 1
    store["farms_helped"] += 3
    store["best_stars"] = max(store["best_stars"], stars)
    _save(store)
    return json.dumps({"ok": True, "text": f"{'★' * stars} You cut {cut:.0f} of a possible {best:.0f} methane across "
                                           "the three farms. Three new farms are asking."})


def _night(store):
    """R4-PH-3: what the field looks like after dark. The haze is the farm's current pressure (0 none, 1 the most)."""
    farm = runstate.farm
    return {
        "herd": farm.herd_size, "haze": round(min(1.0, farm.pressure_fraction() / MAX_PRESSURE), 2),
        "visits": store["night_visits"], "counted": store["cows_counted"],
    }


def night_visit():
    store = _load()
    store["night_visits"] += 1
    _save(store)
    return json.dumps({"ok": True, "text": "The field is quiet."})


def night_count():
    store = _load()
    herd = runstate.farm.herd_size
    if not _real_farm() or not herd:
        return json.dumps({"ok": True, "text": "No cattle out tonight. The grass is resting."})
    store["cows_counted"] += herd
    _save(store)
    return json.dumps({"ok": True, "text": f"{herd} cattle, all present. They barely look up."})


def _barn(store):
    return {
        "parts": store["parts"], "owned": len(store["robots"]), "of": len(ROBOTS),
        "robots": [{"id": key, "name": name, "cost": cost, "what": what, "owned": key in store["robots"],
                    "rounds": store["robots"].get(key, 0), "affordable": store["parts"] >= cost}
                   for key, (name, cost, what) in ROBOTS.items()],
    }


def build_robot(key):
    store = _load()
    if key not in ROBOTS or key in store["robots"] or store["parts"] < ROBOTS[key][1]:
        return json.dumps({"ok": False, "text": "Not enough parts for that robot yet."})
    store["parts"] -= ROBOTS[key][1]
    store["robots"][key] = 0
    _save(store)
    return json.dumps({"ok": True, "text": f"{ROBOTS[key][0]} is at work."})


def more_state():
    """Everything the More to do panel shows, as one JSON string (reading it also notes anything new on the farm)."""
    store = _load()
    before = json.dumps(store, sort_keys=True)
    new = _note_farm(store)
    if json.dumps(store, sort_keys=True) != before:
        _save(store)
    notebook = notebook_rows(store["animals"])
    notebook["new"] = new
    return json.dumps({"notebook": notebook, "officer": _officer(store), "night": _night(store), "barn": _barn(store)})
