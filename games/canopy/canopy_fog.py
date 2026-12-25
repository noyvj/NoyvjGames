"""R4-PC-7: forest fog, an opt-in Settings switch (off by default). Plots you have not explored lie in pale mist;
tending a plot clears it and the plots beside it, and clearing or replanting one clears that one. It only changes what
the grid shows: every action works exactly as without it."""

import canopy_runstate as runstate
from canopy_helpers import event_listeners, ui_pref
from canopy_rules import _edge_neighbours
from canopy_worldvars import UI_PREF_FOG

fog_explored = set()  # plot indices seen (the save's "fog_explored" key); the camp in the middle needs no entry
FOG_REVEAL_KINDS = ("clear", "replant")


def fog_enabled():
    return ui_pref(UI_PREF_FOG) == "true"


def camp_plots():
    """The four plots in the middle, where you start: never in mist."""
    rows, cols = runstate.GRID_ROWS, runstate.GRID_COLS
    return {r * cols + c for r in (rows // 2 - 1, rows // 2) for c in (cols // 2 - 1, cols // 2)}


def in_mist(plot):
    return (fog_enabled() and plot.region == "main" and not plot.blocked
            and plot.index not in fog_explored and plot.index not in camp_plots())


def _fog_listener(kind, index):
    if not isinstance(index, int) or isinstance(index, bool) or not fog_enabled():
        return
    if kind == "tend":
        fog_explored.update([index, *_edge_neighbours(index)])
    elif kind in FOG_REVEAL_KINDS:
        fog_explored.add(index)


event_listeners.append(_fog_listener)


def fog_state_fields():
    inside = sorted(i for i in fog_explored if 0 <= i < len(runstate.plots))
    return {"fog_explored": inside} if inside else {}


def load_fog_state(data):
    fog_explored.clear()
    saved = data.get("fog_explored")
    for index in saved if isinstance(saved, list) else []:
        if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(runstate.plots):
            fog_explored.add(index)
