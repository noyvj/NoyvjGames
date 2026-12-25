"""Button handlers added after the first set (R4): the paint tool and other actions that redraw the forest."""

import json

import canopy_runstate as runstate
from canopy_handlers_core import on_clear, on_replant
from canopy_handlers_panels import on_adopt_plot
from canopy_hazards import fires
from canopy_helpers import _log_event, _write_local_storage_item, ui_pref
from canopy_land import reset_land_run
from canopy_landrules import LAND_MAPS, land_spec, line_cells
from canopy_plot import Plot
from canopy_renderer import render, reset_session
from canopy_survey import _survey_find, survey_queue
from canopy_rules import DIFFICULTY_NORMAL, SCENARIO_NONE
from canopy_worldvars import CHALLENGE_NONE, PACE_NORMAL, UI_PREF_AGE_OVERLAY


def start_land_map(map_id):
    """R4-CA-1: a new forest on a river or road map, with the ordinary rules everywhere else."""
    spec = LAND_MAPS.get(map_id)
    if spec is None:
        return False
    reset_session(grid_size=spec["grid"], difficulty=DIFFICULTY_NORMAL, challenge=CHALLENGE_NONE, pace=PACE_NORMAL,
                  scenario=SCENARIO_NONE, level=None, layout=None, expedition=None, land=map_id, _render_after=False)
    _log_event("map", f"Map started: {spec['title']}", None)
    render()
    return True


def leave_land_map():
    """Back to free play: the forest stays, the river or road goes and its tiles become ordinary new plots."""
    spec = land_spec()
    if spec is None:
        return False
    for index in line_cells(spec):
        runstate.plots[index] = Plot(index)
    runstate.land_map = None
    reset_land_run()
    _log_event("map", f"Left {spec['title']}: free play", None)
    render()
    return True


def quiet_grove_blocked():
    """Why Quiet Grove cannot be switched on right now ("" when it can)."""
    if runstate.current_level is not None or runstate.current_expedition is not None or runstate.current_challenge != CHALLENGE_NONE:
        return "Quiet Grove is for an ordinary forest: leave the level, challenge or expedition first."
    return ""


def set_quiet_grove(on):
    """R4-PC-3: calm mode on or off. Turning it on drops a waiting request without any cost."""
    if on and quiet_grove_blocked():
        return False
    runstate.quiet_grove = bool(on)
    if on:
        runstate.pending_stakeholder_request = None
        runstate.survey_mode = False
        fires.clear()
        runstate.fire_warning = runstate.rival_notice = None
    render()
    return True


def quiet_grove_json():
    return json.dumps({"on": runstate.quiet_grove, "blocked": quiet_grove_blocked()})


def set_age_overlay(on):
    """R4-CA-10: the tree-age view, remembered on this device."""
    _write_local_storage_item(UI_PREF_AGE_OVERLAY, "true" if on else "false")
    render()
    return bool(on)


def age_overlay_on():
    return ui_pref(UI_PREF_AGE_OVERLAY) == "true"


def paint_plot(kind, index):
    """R4-CA-6: the paint tool's one stroke: Clear, Replant or Adopt on one main-forest plot, by the same rules as the
    buttons. Returns True when the plot changed (or, in Survey mode, when the plan did)."""
    if kind not in ("clear", "replant", "adopt") or isinstance(index, bool) or not isinstance(index, int):
        return False
    if not 0 <= index < len(runstate.plots) or runstate.plots[index].blocked:
        return False
    runstate.selected_index = index
    before = (runstate.plots[index].state, runstate.adopted_plot_index, len(survey_queue))
    if kind == "clear" and not (runstate.survey_mode and _survey_find("clear", index)):
        on_clear()
    elif kind == "replant" and not (runstate.survey_mode and _survey_find("replant", index)):
        on_replant()
    elif kind == "adopt" and runstate.adopted_plot_index != index:
        on_adopt_plot()
    changed = before != (runstate.plots[index].state, runstate.adopted_plot_index, len(survey_queue))
    if not changed:
        render()  # still move the cursor to the plot that was touched
    return changed
