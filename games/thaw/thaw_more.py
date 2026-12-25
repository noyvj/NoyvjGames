"""R4-PT: the state the More to do panel (more.js) reads and the actions it can take. Everything it keeps lives in
localStorage["thaw-more-v1"] on this device: nothing here touches a region, a save or the numbers."""

import copy
import json
from pathlib import Path

import thaw_runstate as runstate
from thaw_bridge import _read_local_storage_item, _write_local_storage_item
from thaw_fieldrules import (
    BOARDS, DRONE_LEVELS, DRONE_MAX, KIT, LOG_ENTRIES, MISSIONS, NAME_MAX, PICKS, SKILLS, TEAM, clean_store,
    QUIET_LINES, WINTER_MAX, core_fact, cores_open, lit_tiles, log_entries, mission_problems, orla_comment, tile_sides, wired, wiring_board,
)
from thaw_handlers import _skip_choices, _skip_regions, _units
from thaw_model import deg, region
from thaw_records import climate_archive

STORE_KEY = "thaw-more-v1"
# This module is a lazy pack (modules.json): boot.js copies these into the page's globals once it is in.
PAGE_NAMES = ("more_state", "drone_build", "drone_rename", "drone_puzzle", "drone_tiles", "drone_upgrade",
              "mission_send", "winter_start", "winter_step", "winter_stop")


def _load():
    try:
        return clean_store(json.loads(_read_local_storage_item(STORE_KEY) or "{}"))
    except ValueError:
        return clean_store({})


def _save(store):
    _write_local_storage_item(STORE_KEY, json.dumps(store))


def _answer(ok, text, **extra):
    return json.dumps(dict({"ok": ok, "text": text}, **extra))


def _puzzle_for(index, level):
    width, height = BOARDS[level]
    kinds, start = wiring_board(index * 37 + level * 101, width, height)
    return kinds, start, width, height


def drone_build():
    store = _load()
    if len(store["drones"]) >= DRONE_MAX:
        return _answer(False, f"The hangar holds {DRONE_MAX} drones.")
    number = len(store["drones"]) + 1
    store["drones"].append({"name": f"Drone {number}", "level": 0})
    _save(store)
    return _answer(True, f"Drone {number} is built. Name it, then wire its first upgrade.")


def drone_rename(index, name):
    store = _load()
    name = str(name).strip()[:NAME_MAX]
    if not 0 <= index < len(store["drones"]) or not name:
        return _answer(False, "A drone needs a name.")
    store["drones"][index]["name"] = name
    _save(store)
    return _answer(True, f"Named {name}.")


def drone_puzzle(index):
    """The wiring puzzle for a drone's next upgrade, as JSON (empty object when there is none)."""
    store = _load()
    if not 0 <= index < len(store["drones"]) or store["drones"][index]["level"] >= DRONE_LEVELS:
        return "{}"
    level = store["drones"][index]["level"] + 1
    kinds, start, width, height = _puzzle_for(index, level)
    return json.dumps({"index": index, "level": level, "width": width, "height": height, "rotations": start})


def drone_tiles(index, rotations_json):
    """For the board as turned now: each tile's open sides and which tiles have power."""
    puzzle = json.loads(drone_puzzle(index))
    if not puzzle:
        return "{}"
    kinds, _start, width, height = _puzzle_for(index, puzzle["level"])
    rotations = json.loads(rotations_json)
    return json.dumps({
        "sides": [sorted(tile_sides(kind, turn)) for kind, turn in zip(kinds, rotations)],
        "lit": sorted(lit_tiles(kinds, rotations, width, height)),
        "done": wired(kinds, rotations, width, height),
    })


def drone_upgrade(index, rotations_json):
    puzzle = json.loads(drone_puzzle(index))
    try:
        rotations = [int(r) % 4 for r in json.loads(rotations_json)]
    except (ValueError, TypeError):
        rotations = []
    if not puzzle or len(rotations) != puzzle["width"] * puzzle["height"]:
        return _answer(False, "There is nothing to wire there.")
    kinds, _start, width, height = _puzzle_for(index, puzzle["level"])
    if not wired(kinds, rotations, width, height):
        return _answer(False, "Power does not reach the far end yet.")
    store = _load()
    store["drones"][index]["level"] = puzzle["level"]
    _save(store)
    return _answer(True, f"{store['drones'][index]['name']} is now level {puzzle['level']}.")


def _fleet(store):
    done = sum(d["level"] for d in store["drones"])
    return {
        "drones": store["drones"], "max": DRONE_MAX, "levels": DRONE_LEVELS, "puzzles": done,
        "percent": round(100 * done / (DRONE_MAX * DRONE_LEVELS)),
    }


def _missions(store):
    return {
        "done": len(store["missions"]), "of": len(MISSIONS), "picks": PICKS,
        "team": [{"id": k, "name": name, "skills": [SKILLS[s] for s in skills]} for k, (name, skills) in TEAM.items()],
        "kit": [{"id": k, "name": name} for k, name in KIT.items()],
        "list": [{
            "index": i, "name": name, "story": story, "done": i in store["missions"],
            "jobs": [f"{text} ({SKILLS[skill]}; {' or '.join(KIT[o].lower() for o in options)})"
                     for text, skill, options in jobs],
        } for i, (name, story, jobs) in enumerate(MISSIONS)],
    }


def mission_send(index, people_json, items_json):
    try:
        people, items = json.loads(people_json), json.loads(items_json)
        fine = (0 <= index < len(MISSIONS) and len(set(people)) == PICKS == len(set(items))
                and set(people) <= set(TEAM) and set(items) <= set(KIT))
    except (ValueError, TypeError):
        fine = False
    if not fine:
        return _answer(False, f"Choose {PICKS} people and {PICKS} pieces of kit.")
    missing = mission_problems(index, people, items)
    if missing:
        return _answer(False, "The team came back safe to try again. " + " ".join(missing))
    store = _load()
    if index not in store["missions"]:
        store["missions"] = sorted(store["missions"] + [index])
        _save(store)
    return _answer(True, f"{MISSIONS[index][0]}: done. The team is home, and grateful people send tea.")


def _furthest():
    """The furthest round reached by the run on screen or any run before it (the Director sandbox does not count)."""
    seen = [entry.get("furthest_round", 1) for entry in climate_archive.values()]
    return max(seen + ([region.round_number] if runstate.sandbox is None else []))


def _orla(store):
    reached = _furthest()
    if reached > store["log_round"]:
        store["log_round"] = reached
        _save(store)
    run = {
        "round": region.round_number, "melting": region.is_melting(),
        "protect": region.capacity["preserve"] + region.capacity["monitor"], "output": region.capacity["output"],
        "saved": max(0.0, region.temperature_saved()),
    }
    return {"entries": log_entries(store["log_round"]), "of": len(LOG_ENTRIES), "comment": orla_comment(run)}


def _ice_data():
    """data/ice_cores.json: handed in by the boot script, or read beside this file (tests)."""
    try:
        import js  # noqa: PLC0415

        raw = getattr(js, "ICE_CORES_JSON", None)
        if raw is None:
            raw = (Path(__file__).resolve().parent / "data" / "ice_cores.json").read_text(encoding="utf-8")
        data = json.loads(str(raw))
        return data if isinstance(data.get("ice_cores"), list) else None
    except (ImportError, OSError, ValueError, AttributeError):
        return None


def _ice():
    data = _ice_data()
    if data is None:
        return {"cores": [], "open": 0, "of": 0, "source": "The ice core list could not be loaded."}
    cores = data["ice_cores"]
    count = cores_open(_furthest(), len(cores))
    return {
        "open": count, "of": len(cores),
        "source": f"Source: {data['source']['name']}, {data['source']['publisher']}; a dated snapshot read on {data['read']}. "
                  "The age is the span of the named dataset, which can be shorter than the whole core.",
        "cores": [{
            "number": i + 1, "open": i < count, "round": i + 2,
            **({"name": c["site_name"], "place": c["place"].split(">")[-1], "fact": core_fact(c),
                "study": c["noaa_study_id"], "url": c["study_url"], "cite": c.get("publication") or ""} if i < count else {}),
        } for i, c in enumerate(cores)],
    }


_winter = {}  # the copy being watched (never saved, never the real regions)


def winter_start():
    if runstate.sandbox is not None:
        return _answer(False, "The watch waits while the Director sandbox is open.")
    _winter.clear()
    _winter.update({
        "ticks": 0,
        "regions": [(name, copy.deepcopy(r), _skip_choices(name, r)) for name, r in _skip_regions()],
        "start": [r.temperature for _name, r in _skip_regions()],
    })
    plan = "; ".join(f"{name}: {_units(choices)}" for name, _r, choices in _winter["regions"] if _units(choices))
    return _answer(True, "The long winter begins. " + (f"The saved plan is {plan}." if plan
                                                        else "Nothing was bought last, so the plan is to wait."))


def winter_step():
    """One round of the watched copy, as one line."""
    if not _winter or _winter["ticks"] >= WINTER_MAX:
        return json.dumps({"line": "The watch is over.", "done": True})
    news = []
    for name, copied, choices in _winter["regions"]:
        for category in ("preserve", "monitor", "output"):
            for _ in range(min(choices.get(category, 0), 200)):
                if not copied.invest(category):
                    break
        copied.advance_round()
        if "melt" in copied.round_events:
            news.append(f"{name} begins to melt")
        elif "critical" in copied.round_events:
            news.append(f"{name} is now critical")
    _winter["ticks"] += 1
    temps = " · ".join(f"{name[-1]} {deg(r.temperature, plus=True)}" for name, r, _c in _winter["regions"])
    words = "; ".join(news) + "." if news else QUIET_LINES[_winter["ticks"] % len(QUIET_LINES)]
    return json.dumps({"line": f"Round {_winter['regions'][0][1].round_number}: {temps}. {words}",
                       "done": _winter["ticks"] >= WINTER_MAX})


def winter_stop():
    if not _winter:
        return _answer(True, "Nothing was being watched.")
    ticks = _winter["ticks"]
    parts = [f"{name} went from {deg(start, plus=True)} to {deg(r.temperature, plus=True)}"
             + (" and is melting" if r.is_melting() else " and stayed frozen")
             for (name, r, _c), start in zip(_winter["regions"], _winter["start"])]
    _winter.clear()
    store = _load()
    store["winters"] += ticks
    _save(store)
    return _answer(True, f"Welcome back. Over {ticks} watched rounds, " + "; ".join(parts)
                   + ". Your real station is exactly as you left it.")


def more_state():
    """Everything the More to do panel shows, as one JSON string."""
    store = _load()
    return json.dumps({"fleet": _fleet(store), "missions": _missions(store), "orla": _orla(store), "ice": _ice(), "winter": {"watched": store["winters"]}})
