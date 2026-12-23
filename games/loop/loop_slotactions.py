"""H-5: switching between the three chain slots and renaming them (the table and its save format are in loop_slots.py)."""

from js import document

import loop_runstate as runstate
from loop_achievements import _seed_achievement_toast_baseline
from loop_loading import load_state
from loop_career import new_chain
from loop_planner import plan_clear
from loop_renderer import render
from loop_savegame import get_state
from loop_slots import (
    SHARED_KEYS, SLOT_COUNT, clean_name, live_percent, slot_now, slot_table, slots_to_save,
    state_is_usable,
)


def switch_slot(index):
    """Puts the chain in play away in its slot and brings the chosen slot's chain back (a fresh chain for an empty slot).
    Nothing is lost either way: both chains stay in the save. Returns True when something changed."""
    if not (isinstance(index, int) and not isinstance(index, bool) and 0 <= index < SLOT_COUNT) or index == runstate.active_slot or runstate.parked_chain is not None:
        return False
    whole = get_state()
    entry = slot_table[runstate.active_slot]
    entry["state"] = {key: value for key, value in whole.items() if key not in SHARED_KEYS}
    entry["played"], entry["pct"] = slot_now(), live_percent()
    target = slot_table[index]
    runstate.active_slot = index
    snapshot, target["state"] = target["state"], None
    if snapshot is not None and state_is_usable(snapshot):
        merged = dict(snapshot)
        merged.update({key: whole[key] for key in SHARED_KEYS if key in whole})
        merged.update(slots_to_save())
        load_state(merged)
        return True
    runstate.chain = new_chain()  # an empty slot starts a new chain; the career and counters carry on
    plan_clear()
    render()
    _seed_achievement_toast_baseline()
    return True


def _make_slot_handler(index):
    def handler(event=None):
        if switch_slot(index):
            name = slot_table[index]["name"]
            document.getElementById("slot-status").innerText = f"Switched to {name}."
    return handler


def _make_slot_rename_handler(index):
    def handler(event=None):
        slot_table[index]["name"] = clean_name(getattr(document.getElementById(f"slot-{index}-name-input"), "value", ""), index)
        render()
    return handler
