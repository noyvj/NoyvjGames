"""R4-PH: the state the More to do panel (more.js) reads and the actions it can take. Everything it keeps lives in
localStorage["herd-nature-v1"] on this device: nothing here touches the farm, a save or the numbers."""

import json

import herd_runstate as runstate
from herd_nature import animals_here, clean_store, notebook_rows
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
    new = [a for a in animals_here(_snapshot()) if a not in store["animals"]]
    store["animals"] += new
    return new


def more_state():
    """Everything the More to do panel shows, as one JSON string (reading it also notes anything new on the farm)."""
    store = _load()
    before = json.dumps(store, sort_keys=True)
    new = _note_farm(store)
    if json.dumps(store, sort_keys=True) != before:
        _save(store)
    notebook = notebook_rows(store["animals"])
    notebook["new"] = new
    return json.dumps({"notebook": notebook})
