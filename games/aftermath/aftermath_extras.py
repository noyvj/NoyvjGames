"""R4-PA: the state the "More to do" panel (extras.js) reads and the actions it can take."""

import json

import aftermath_runstate as runstate
from aftermath_bonuses import convoy_due, convoy_given
from aftermath_extrasdata import CONVOY_AMOUNTS, TOWNS, cabinet_rows, convoy_return, goal_rows, night_view
from aftermath_persist import save_meta
from aftermath_renderer import render
from aftermath_rules import EVENT_LABEL, SKILLS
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


def extras_state():
    """Everything the More to do panel shows, as one JSON string."""
    return json.dumps({"goals": _goals(), "cabinet": _cabinet(), "night": _night(), "convoys": _convoys()})
