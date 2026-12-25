"""Side activities that count toward your own collections (routine card, camera traps, drone, seeds and so on). The
rules are here; grove-*.js draws them. Nothing here is timed and nothing can be lost."""

import json

import canopy_runstate as runstate
from canopy_forestlog import wildlife_species_for_plot
from canopy_helpers import event_listeners, plot_coordinate_label
from canopy_journal import grove_add, grove_count, grove_get, grove_set
from canopy_rules import ACCRUING_STATES, MATURITY_TICKS, REPLANTING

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


# --- shared by the plot activities -----------------------------------------------------------------------------------
def plot_views():
    """What the side activities may know about each real plot of the main forest (read-only)."""
    return [{
        "index": p.index, "label": plot_coordinate_label(p.index), "state": p.state, "rings": p.rings(),
        "wild": p.has_wildlife(), "animal": wildlife_species_for_plot(p.index)[1], "species": p.species or "standard",
        "soil_dip": p.soil_dip_ticks > 0, "scars": len(p.scars), "cleared": p.clear_count,
    } for p in runstate.plots if not p.blocked]


def plot_views_json():
    return json.dumps({"plots": plot_views(), "cols": runstate.GRID_COLS, "selected": runstate.selected_index})


# --- R4-PC-30: the cross-section of one plot -------------------------------------------------------------------------
# Soil horizon names and order: https://en.wikipedia.org/wiki/Soil_horizon (read 2026-12-25).
SOIL_LAYERS = (
    ("O", "Litter", "Fallen leaves and other plant matter, not yet broken down."),
    ("A", "Topsoil", "Dark mineral soil mixed with humus: most of the soil life is here."),
    ("E", "Washed layer", "A pale layer that water has washed minerals out of. Not every soil has one."),
    ("B", "Subsoil", "Where clay and iron washed down from above collect."),
    ("C", "Loose rock", "Weathered parent material that has barely become soil."),
    ("R", "Bedrock", "Solid rock."),
)


def cross_section_json(index):
    views = {v["index"]: v for v in plot_views()}
    if index not in views:
        return ""
    view = views[index]
    grove_add("sections", index)
    standing = view["state"] in ACCRUING_STATES
    depth = min(4, 1 + view["rings"] // 3) if standing else 0
    notes = []
    if not standing:
        notes.append("Nothing stands here. Old roots are slowly breaking down in the topsoil.")
    else:
        notes.append(("The roots are young and stay in the topsoil.", "The roots reach the washed layer.",
                      "The roots reach down into the subsoil.", "Deep roots run down to the loose rock.")[depth - 1])
    if view["soil_dip"]:
        notes.append("The topsoil is thin and pale: it was clear-cut and is still healing.")
    if view["wild"]:
        notes.append("There are burrows under the roots.")
    if view["scars"]:
        notes.append("Clearings next door have left their mark on the rings above.")
    return json.dumps(dict(view, depth=depth, notes=notes, layers=[{"code": c, "name": n, "text": t} for c, n, t in SOIL_LAYERS],
                           looked=len(grove_get("sections", [])), total=len(views)))


# --- R4-PC-22: the drone surveyor ------------------------------------------------------------------------------------
STATE_WORDS = {"preserved": "standing forest", "cleared": "cleared ground", "replanting": "young trees", "recovered": "regrown forest"}
DRONE_LOG_LIMIT = 12


def _scan_line(view):
    parts = [STATE_WORDS.get(view["state"], view["state"])]
    if view["state"] in ACCRUING_STATES:
        parts.append(f"{view['rings']} ring{'s' if view['rings'] != 1 else ''}")
    if view["wild"]:
        parts.append(f"{view['animal']} seen")
    if view["soil_dip"]:
        parts.append("thin soil")
    if view["cleared"]:
        parts.append(f"cleared {view['cleared']} time{'s' if view['cleared'] != 1 else ''}")
    return f"{view['label']}: " + ", ".join(parts)


def drone_scan(index=None):
    """Scans a plot (by default the first one the drone has not mapped). Returns the plot scanned, or -1."""
    views = plot_views()
    if index is None:
        mapped = grove_get("drone_plots", [])
        index = next((v["index"] for v in views if v["index"] not in mapped), views[0]["index"] if views else -1)
    view = next((v for v in views if v["index"] == index), None)
    if view is None:
        return -1
    grove_add("drone_plots", index)
    grove_count("drone_scans")
    grove_set("drone_log", ([_scan_line(view)] + grove_get("drone_log", []))[:DRONE_LOG_LIMIT])
    return index


def drone_json():
    views = plot_views()
    mapped = grove_get("drone_plots", [])
    return json.dumps({
        "scans": grove_get("drone_scans", 0), "log": grove_get("drone_log", []), "total": len(views),
        "mapped": [v["index"] for v in views if v["index"] in mapped],
    })
