"""R4-PA: the state the "More to do" panel (extras.js) reads and the actions it can take."""

import json

import aftermath_runstate as runstate
from aftermath_extrasdata import cabinet_rows, goal_rows, night_view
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


def extras_state():
    """Everything the More to do panel shows, as one JSON string."""
    return json.dumps({"goals": _goals(), "cabinet": _cabinet(), "night": _night()})
