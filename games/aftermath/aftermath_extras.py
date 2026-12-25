"""R4-PA: the state the "More to do" panel (extras.js) reads and the actions it can take."""

import json

import aftermath_runstate as runstate
from aftermath_extrasdata import goal_rows
from aftermath_rules import SKILLS
from aftermath_skillmap import skill_rank


def _goals():
    names = {skill_id: SKILLS[skill_id]["label"] for skill_id in SKILLS}
    return goal_rows(runstate.skill_tree.unlocked, skill_rank, names)


def extras_state():
    """Everything the More to do panel shows, as one JSON string."""
    return json.dumps({"goals": _goals()})
