"""I-6: the switch between region slots. It comes after drift_savestate (it parks a region with get_state() and brings one
back with load_state()); drift_handlers reaches it through drift_slots.switcher."""

from datetime import date

import drift_runstate as runstate
from drift_model_region import region
from drift_plans import autopilot_log
from drift_collection import _seed_achievement_toast_baseline
from drift_undo import _take_round_start_snapshot
from drift_slots import SLOT_COUNT, slot_entry, slots, switcher
from drift_renderer import render
from drift_savestate import get_state, load_state

# What belongs to one region among the run variables: reset before another region takes the screen (I-6).
_REGION_RUN_DEFAULTS = {
    "neighbor": None, "neighbor_support_sent": 0.0, "coda_visible": False, "round_start_snapshot": None,
    "rewind_snapshot": None, "rewind_armed": False, "round_tools_message": "", "collection_note": "",
    "calendar_note_text": "", "council_note_text": "", "summary_note_text": "", "skin_note": "", "template_note": "",
    "load_note_text": "", "tier_note_text": "", "assisted_run": False, "opt_in_run": False, "save_baseline_round": 1,
    "nudge_snooze_round": 0, "band_note_text": "", "report_note_text": "", "whatif": None,
}


def switch_slot(number):
    """I-6: park the region on screen and bring up slot `number` (a new region if it is empty)."""
    if not number.isdigit() or int(number) >= SLOT_COUNT or int(number) == slots["active"]:
        return ""
    target = int(number)
    parked = dict(slots["parked"])
    parked[slots["active"]] = slot_entry(get_state(), date.today().isoformat())
    entry = parked.pop(target, None)
    region.__init__()
    for name, value in _REGION_RUN_DEFAULTS.items():
        setattr(runstate, name, value)
    autopilot_log.clear()
    load_state(entry["state"] if entry else {})
    runstate.load_note_text = ""
    slots["active"], slots["parked"] = target, parked
    runstate.round_start_snapshot = _take_round_start_snapshot()
    runstate.save_baseline_round = region.round_number
    _seed_achievement_toast_baseline()
    render()
    return f"Now playing {region.region_name or f'Region {target + 1}'}, round {region.round_number}."


switcher["run"] = switch_slot
