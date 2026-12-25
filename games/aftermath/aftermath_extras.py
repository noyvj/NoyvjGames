"""R4-PA: the state the "More to do" panel (extras.js) reads and the actions it can take."""

import json

from js import localStorage

import aftermath_runstate as runstate
from aftermath_bonuses import convoy_due, convoy_given
from aftermath_extrasdata import (
    CLINIC_EVENTS, CLINIC_KEPT, CLINIC_RECOVERY, CONVOY_AMOUNTS, SUPPLIES, TOWNS, cabinet_rows, clinic_puzzle,
    MARATHON_EVENTS, convoy_return, goal_rows, judge_clinic, marathon_schedule, night_view,
)
from aftermath_model_run import RunState
from aftermath_persist import _storage_write, save_meta
from aftermath_renderer import render
from aftermath_rules import EVENT_LABEL, MARATHON_STORAGE_KEY, SKILLS
from aftermath_savestate import get_state, load_state
from aftermath_skillmap import skill_rank


def _goals():
    names = {skill_id: SKILLS[skill_id]["label"] for skill_id in SKILLS}
    return goal_rows(runstate.skill_tree.unlocked, skill_rank, names)


def _cabinet():
    faced = set(runstate.legacy_events)
    faced.update(entry.get("type") for entry in runstate.run.event_log if isinstance(entry, dict))
    cabinet = cabinet_rows(faced)
    for item in cabinet["items"]:
        item["event"] = EVENT_LABEL[item["id"]]
    return cabinet


def _night():
    view = night_view(runstate.run.damage_taken, runstate.run.event_index)
    view["touches"] = [goal["id"] for goal in _goals() if goal["done"]]
    return view


def _convoy_block(run):
    """Why no convoy can leave right now ("" when one can)."""
    if runstate.watch_active:
        return "Convoys wait while you are watching."
    if run.normalised or run.custom_events:
        return "Convoys do not leave during challenge runs or built schedules."
    if not run.event_index:
        return "A convoy can leave once you have come through an event."
    if run.is_complete():
        return "This run is over. A convoy can leave during the next one."
    if any(c["run"] == run.run_number for c in runstate.meta.get("extras", {}).get("convoys", [])):
        return "This run's convoy has left. One a run."
    return ""


def _convoys():
    run = runstate.run
    extras = runstate.meta.get("extras", {})
    given = extras.get("given", {})
    waiting = sum(convoy_return(c["sent"]) for c in extras.get("convoys", []) if c["arrived"] is None)
    block = _convoy_block(run)
    note = ""
    if convoy_given(run):
        note = f"Help arrived this run: +{convoy_given(run)} resources."
    elif convoy_due(run):
        note = f"Help on the road: +{convoy_due(run)} resources with this run's first event."
    elif waiting:
        note = f"Owed to you: +{waiting} resources, with the first event of a later run."
    return {
        "block": block, "note": note,
        "towns": [{"id": key, "name": name, "given": given.get(key, 0), "level": given.get(key, 0) // 40}
                  for key, name in TOWNS.items()],
        "amounts": [{"amount": a, "back": convoy_return(a), "affordable": not block and run.resources >= a}
                    for a in CONVOY_AMOUNTS],
    }


def _result(ok, text):
    render()
    return json.dumps({"ok": ok, "text": text})


def send_convoy(town, amount):
    run = runstate.run
    block = _convoy_block(run)
    if block or town not in TOWNS or amount not in CONVOY_AMOUNTS or run.resources < amount:
        return _result(False, block or "Not enough resources for that convoy.")
    run.resources -= amount
    extras = runstate.meta.setdefault("extras", {})
    extras.setdefault("convoys", []).append({"town": town, "sent": amount, "run": run.run_number, "arrived": None})
    given = extras.setdefault("given", {})
    given[town] = given.get(town, 0) + amount
    save_meta()
    return _result(True, f"{amount} resources left for {TOWNS[town]}. They will send {convoy_return(amount)} back in a later run.")


def _clinic_case():
    """(event index, log entry) of the heat event a clinic can follow right now, else (None, None)."""
    run = runstate.run
    index = run.event_index - 1
    if runstate.watch_active or run.normalised or index < 0 or index >= len(run.event_log):
        return None, None
    entry = run.event_log[index]
    if entry.get("type") not in CLINIC_EVENTS or "clinic" in entry:
        return None, None
    return index, entry


def _clinic():
    index, entry = _clinic_case()
    done = runstate.meta.get("extras", {}).get("clinic", [])
    block = {"open": index is not None, "solved": len(done), "helped": len(done) * 4}
    if index is None:
        return block
    cases, shelf = clinic_puzzle(runstate.run.run_number, index)
    block["key"] = f"{runstate.run.run_number}:{index}"
    block["names"] = SUPPLIES
    block["shelf"] = [{"id": k, "name": v, "count": shelf[k]} for k, v in SUPPLIES.items() if shelf[k]]
    block["cases"] = [{"name": n, "sign": s, "options": [list(o) for o in options]} for n, s, options in cases]
    block["recovers"] = 0 if runstate.run.is_complete() else max(5, round(entry["damage"] * CLINIC_RECOVERY))
    return block


def solve_clinic(picks_json):
    index, entry = _clinic_case()
    if index is None:
        return _result(False, "The clinic is closed until the next heatwave.")
    cases, shelf = clinic_puzzle(runstate.run.run_number, index)
    problem = judge_clinic(cases, shelf, json.loads(picks_json))
    if problem:
        return json.dumps({"ok": False, "text": problem})  # nothing changes: just try again
    gained = 0 if runstate.run.is_complete() else max(5, round(entry["damage"] * CLINIC_RECOVERY))
    entry["clinic"] = gained
    runstate.run.resources += gained
    done = runstate.meta.setdefault("extras", {}).setdefault("clinic", [])
    key = f"{runstate.run.run_number}:{index}"
    if key not in done:
        done.append(key)
        del done[:-CLINIC_KEPT]
        save_meta()
    return _result(True, "Everyone is looked after." + (f" The town recovers {gained} resources." if gained else
                                                        " The run is over, so this one counts toward your helped total."))


def _kept_marathon():
    """The marathon kept in this browser, if it is one that has not been finished."""
    try:
        data = json.loads(localStorage.getItem(MARATHON_STORAGE_KEY) or "")
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("marathon") is not True:
        return None
    number = data.get("run_number")
    if not isinstance(number, int) or number <= runstate.highest_awarded_run:
        return None
    return data


def keep_marathon():
    """R4-PA-5: keeps the marathon in progress in this browser, so closing the tab loses nothing."""
    run = runstate.run
    if run.marathon and not run.is_complete() and not runstate.watch_active:
        _storage_write(MARATHON_STORAGE_KEY, json.dumps(get_state()))  # never raises; a full store shows on the badge


def _marathon():
    run = runstate.run
    record = runstate.meta.get("extras", {}).get("marathon", {"finished": 0, "best": 0})
    kept = _kept_marathon()
    return {
        "events": MARATHON_EVENTS, "running": bool(run.marathon and not run.is_complete()),
        "at": run.event_index if run.marathon else 0, "finished": record["finished"], "best": record["best"],
        "can_start": run.can_change_options() and not run.marathon and not runstate.watch_active,
        "resume": kept.get("event_index", 0) if kept and not run.marathon else None,
    }


def start_marathon():
    if not _marathon()["can_start"]:
        return _result(False, "A marathon starts between runs: finish this one, or start a new run first.")
    number = max(0 if runstate.run.normalised else runstate.run.run_number, runstate.highest_awarded_run)
    if runstate.run.is_complete() or runstate.run.normalised:
        number += 1
    run = RunState(run_number=max(1, number), custom_events=marathon_schedule(max(1, number)), custom_name="Marathon")
    run.marathon = True
    runstate.run = run
    keep_marathon()
    return _result(True, f"Marathon begun: {MARATHON_EVENTS} events, as slowly as you like.")


def resume_marathon():
    kept = _kept_marathon()
    if kept is None:
        return _result(False, "No marathon is waiting.")
    try:
        load_state(kept)
    except (KeyError, TypeError, ValueError):
        return _result(False, "That kept marathon could not be read.")
    return _result(True, f"Welcome back: {runstate.run.event_index} of {MARATHON_EVENTS} events behind you.")


def extras_state():
    """Everything the More to do panel shows, as one JSON string."""
    return json.dumps({"goals": _goals(), "cabinet": _cabinet(), "night": _night(), "convoys": _convoys(), "clinic": _clinic(), "marathon": _marathon()})
