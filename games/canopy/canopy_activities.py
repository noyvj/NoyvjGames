"""Side activities that count toward your own collections (routine card, camera traps, drone, seeds and so on). The
rules are here; grove-*.js draws them. Nothing here is timed and nothing can be lost."""

import json

import canopy_runstate as runstate
from canopy_helpers import event_listeners, plot_coordinate_label
from canopy_journal import grove_add, grove_count, grove_get, grove_set
from canopy_rules import MATURITY_TICKS, REPLANTING

# --- R4-PC-16: the routine card --------------------------------------------------------------------------------------
CHORES = (
    ("water", "Water a young tree (Tend a replanting plot)"),
    ("tend", "Tend any plot"),
    ("replant", "Replant a bare plot"),
    ("wildlife", "Visit an animal (select a plot with wildlife)"),
    ("rings", "Read the rings (select a fully grown plot)"),
    ("adopt", "Look in on your adopted tree"),
)
CHORE_IDS = tuple(chore for chore, _label in CHORES)
visit_done = set()  # chores ticked this visit (not stored: each visit starts fresh)


def routine_chores():
    return [c for c in grove_get("routine", []) if c in CHORE_IDS][:3]


def routine_toggle(chore):
    """Picks or drops one of the three chores on the card. Returns the card."""
    chosen = routine_chores()
    if chore in chosen:
        chosen.remove(chore)
    elif chore in CHORE_IDS and len(chosen) < 3:
        chosen.append(chore)
    grove_set("routine", chosen)
    _check_routine()
    return chosen


def _check_routine():
    chosen = routine_chores()
    if len(chosen) == 3 and set(chosen) <= visit_done and "routine_done" not in visit_done:
        visit_done.add("routine_done")
        grove_count("routines")


def routine_note(chore):
    if chore in CHORE_IDS and chore not in visit_done:
        visit_done.add(chore)
        _check_routine()


def _routine_listener(kind, index):
    plot = runstate.plots[index] if isinstance(index, int) and 0 <= index < len(runstate.plots) else None
    if kind == "replant":
        routine_note("replant")
    elif kind == "tend":
        routine_note("tend")
        if plot is not None and plot.state == REPLANTING:
            routine_note("water")
    elif kind == "select" and plot is not None:
        if plot.has_wildlife():
            routine_note("wildlife")
        if plot.ticks_intact >= MATURITY_TICKS:
            routine_note("rings")
        if index == runstate.adopted_plot_index:
            routine_note("adopt")


def routine_json():
    chosen = routine_chores()
    return json.dumps({
        "chores": [{"id": c, "label": label, "picked": c in chosen, "done": c in visit_done} for c, label in CHORES],
        "picked": chosen, "complete": len(chosen) == 3 and set(chosen) <= visit_done,
        "routines": grove_get("routines", 0),
    })


event_listeners.append(_routine_listener)
