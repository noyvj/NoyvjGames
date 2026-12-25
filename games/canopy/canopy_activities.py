"""Side activities that count toward your own collections (routine card, camera traps, drone, seeds and so on). The
rules are here; grove-*.js draws them. Nothing here is timed and nothing can be lost."""

import json

import canopy_runstate as runstate
from canopy_achievements import ACHIEVEMENT_CHECKS, ACHIEVEMENT_PROGRESS, achievement_ledger
from canopy_forestlog import WILDLIFE_SPECIES, species_seen, wildlife_species_for_plot
from canopy_hazards import fires
from canopy_helpers import _gb_hash, event_listeners, plot_coordinate_label
from canopy_journal import grove_add, grove_count, grove_get, grove_set
from canopy_rules import (
    ACCRUING_STATES, BARE, MATURITY_TICKS, PRESERVED, RECOVERED, REPLANTING, SEASONS, current_season,
)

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


# --- R4-PC-23: camera traps ------------------------------------------------------------------------------------------
# The scene is 300 by 200; the animal stands still, so there is no hurry. A shot is framed by where the viewfinder is.
CAMERA_STAR_DISTANCES = (18, 45, 75)  # three, two and one star


def camera_spot(index, shot):
    return 60 + _gb_hash(2301, index, shot) % 181, 60 + _gb_hash(2302, index, shot) % 91


def camera_json(index):
    view = next((v for v in plot_views() if v["index"] == index), None)
    album = grove_get("album", {})
    shot = grove_get("camera_shots", 0)
    result = {
        "plots": [v["index"] for v in plot_views() if v["wild"]], "photos": shot,
        "album": [{"icon": icon, "name": name, "stars": album.get(name, 0)} for icon, name in WILDLIFE_SPECIES],
    }
    if view is not None and view["wild"]:
        icon, name = wildlife_species_for_plot(index)
        x, y = camera_spot(index, shot)
        result.update(index=index, label=view["label"], animal=name, icon=icon, x=x, y=y)
    return json.dumps(result)


def camera_snap(index, x, y):
    """Takes the picture with the viewfinder centred on (x, y). Returns 0 to 3 stars, or -1 with no animal there."""
    view = next((v for v in plot_views() if v["index"] == index), None)
    if view is None or not view["wild"]:
        return -1
    name = wildlife_species_for_plot(index)[1]
    spot_x, spot_y = camera_spot(index, grove_get("camera_shots", 0))
    away = ((x - spot_x) ** 2 + (y - spot_y) ** 2) ** 0.5
    stars = sum(away <= limit for limit in CAMERA_STAR_DISTANCES)
    if stars:
        grove_count("camera_shots")
        album = grove_get("album", {})
        album[name] = max(stars, album.get(name, 0))
        grove_set("album", album)
    return stars


# --- R4-PC-26: the nursery ------------------------------------------------------------------------------------------
# Planting and tending give you a seedling of that plot's species. Three matching ones merge into a rarer kind (made-up
# game kinds). No timers, no energy, and nothing is ever taken except by your own merge.
NURSERY_KINDS = {
    "standard": ("Forest seedling", "Silver birch", "Ghost birch"),
    "pine": ("Pine seedling", "Blue pine", "Starlit pine"),
    "oak": ("Acorn", "Copper oak", "Golden-crown oak"),
    "orchard": ("Apple pip", "Honey apple", "Moon apple"),
    "meadow": ("Wildflower seed", "Sky poppy", "Lantern orchid"),
}
NURSERY_CAP = 99


def _nursery():
    stored = grove_get("nursery", {})
    tray = {}
    for species, names in NURSERY_KINDS.items():
        counts = stored.get(species) if isinstance(stored.get(species), list) else []
        tray[species] = [min(NURSERY_CAP, c) if type(c) is int and c > 0 else 0 for c in (counts + [0, 0, 0])[:len(names)]]
    return tray


def nursery_gain(species):
    tray = _nursery()
    species = species if species in tray else "standard"
    tray[species][0] = min(NURSERY_CAP, tray[species][0] + 1)
    grove_set("nursery", tray)


def nursery_merge(species, tier):
    """Turns three of one kind into one of the next kind."""
    tray = _nursery()
    if species not in tray or type(tier) is not int or not 0 <= tier < 2 or tray[species][tier] < 3:
        return False
    tray[species][tier] -= 3
    tray[species][tier + 1] = min(NURSERY_CAP, tray[species][tier + 1] + 1)
    grove_set("nursery", tray)
    grove_count("merges")
    grove_add("rare_kinds", NURSERY_KINDS[species][tier + 1])
    return True


def nursery_json():
    tray, found = _nursery(), grove_get("rare_kinds", [])
    return json.dumps({
        "rows": [{"species": s, "kinds": [{"name": n, "count": tray[s][i], "known": i == 0 or n in found} for i, n in enumerate(names)]}
                 for s, names in NURSERY_KINDS.items()],
        "merges": grove_get("merges", 0), "rare": len(found), "rare_total": 2 * len(NURSERY_KINDS),
    })


def _nursery_listener(kind, index):
    if kind in ("replant", "tend") and type(index) is int and 0 <= index < len(runstate.plots):
        species = runstate.plots[index].species or "standard"
        nursery_gain(species)
        if kind == "replant":
            grove_add("planted_kinds", species)  # R4-PC-28: the recipe book remembers


event_listeners.append(_nursery_listener)


# --- R4-PC-15: the explorer achievements -----------------------------------------------------------------------------
EXPLORER_STATES = (PRESERVED, BARE, REPLANTING, RECOVERED)
EXPLORER_ACTIVITY_GOAL = 10
EXPLORER_IDS = (
    "explorer_hands", "explorer_answers", "explorer_bond", "explorer_seasons", "explorer_year_round",
    "explorer_faces", "explorer_seeds", "explorer_neighbours", "explorer_curious",
)


def explored(prefix):
    """The things of one sort tried so far ("act", "season", "work", "state", "species")."""
    return {tag.split(":", 1)[1] for tag in grove_get("explored", []) if tag.startswith(prefix + ":")}


def _explore(*tags):
    known = grove_get("explored", [])
    new = [t for t in tags if t not in known]
    if new:
        grove_set("explored", known + new)


def _explorer_listener(kind, index):
    plot = runstate.plots[index] if type(index) is int and 0 <= index < len(runstate.plots) else None
    if kind in ("tend", "replant", "clear"):
        _explore("act:" + kind)
        if kind != "clear":
            _explore("work:" + current_season())
        if kind == "replant" and plot is not None:
            _explore("species:" + (plot.species or "standard"))
    if kind == "tick" or kind in ("tend", "replant", "clear"):
        tags = ["season:" + current_season()]
        tags += ["state:" + p.state for p in runstate.plots if not p.blocked]
        if runstate.stakeholder_grants_count:
            tags.append("act:grant")
        if runstate.stakeholder_declines_count:
            tags.append("act:decline")
        if runstate.adopted_plot_index is not None:
            tags.append("act:adopt")
        if any(p.specialization for p in runstate.plots):
            tags.append("act:specialize")
        if runstate.total_replants:
            tags.append("act:replant")
        if any(p.clear_count for p in runstate.plots):
            tags.append("act:clear")
        _explore(*dict.fromkeys(tags))


def _did(*names):
    return set(names) <= explored("act")


_EXPLORER_GOALS = {
    "explorer_seasons": (lambda: len(explored("season")), len(SEASONS)),
    "explorer_year_round": (lambda: len(explored("work")), len(SEASONS)),
    "explorer_faces": (lambda: len(explored("state")), len(EXPLORER_STATES)),
    "explorer_seeds": (lambda: len(explored("species") & set(NURSERY_KINDS)), len(NURSERY_KINDS)),
    "explorer_neighbours": (lambda: len(species_seen()), len(WILDLIFE_SPECIES)),
    "explorer_curious": (lambda: len(grove_get("opened", [])), EXPLORER_ACTIVITY_GOAL),
}

ACHIEVEMENT_CHECKS.update({
    "explorer_hands": lambda: _did("clear", "replant", "tend"),
    "explorer_answers": lambda: _did("grant", "decline"),
    "explorer_bond": lambda: _did("adopt", "specialize"),
})
ACHIEVEMENT_CHECKS.update({
    name: lambda count=count, goal=goal: count() >= goal for name, (count, goal) in _EXPLORER_GOALS.items()
})
ACHIEVEMENT_CHECKS["explorer_complete"] = lambda: all(
    ACHIEVEMENT_CHECKS[name]() or name in achievement_ledger for name in EXPLORER_IDS
)
ACHIEVEMENT_PROGRESS.update({
    name: lambda count=count, goal=goal: (min(count(), goal), goal) for name, (count, goal) in _EXPLORER_GOALS.items()
})
ACHIEVEMENT_PROGRESS["explorer_complete"] = lambda: (
    sum(ACHIEVEMENT_CHECKS[n]() or n in achievement_ledger for n in EXPLORER_IDS), len(EXPLORER_IDS))

event_listeners.append(_explorer_listener)


# --- R4-PC-19: the silent stag ---------------------------------------------------------------------------------------
STAG_MOODS = ("proud", "calm", "sad", "wary")


def stag_on():
    return grove_get("stag_on", False)


def set_stag(on):
    grove_set("stag_on", bool(on))


def stag_mood():
    """What the stag feels about the forest, told only through posture."""
    standing = [p for p in runstate.plots if not p.blocked]
    if fires:
        mood = "wary"
    elif standing and sum(p.state in (BARE, REPLANTING) for p in standing) * 4 > len(standing):
        mood = "sad"
    elif any(p.has_wildlife() for p in standing):
        mood = "proud"
    else:
        mood = "calm"
    return mood


def stag_json():
    mood = stag_mood()
    if stag_on():
        grove_add("stag_moods", mood)
    return json.dumps({"on": stag_on(), "mood": mood, "seen": len(grove_get("stag_moods", [])), "total": len(STAG_MOODS)})


# --- R4-PC-25: the guided ramp ---------------------------------------------------------------------------------------
# Offered only to a brand new keeper, and only used if they say yes: tools appear over the first half hour of play.
RAMP_STAGE_SECONDS = 300
RAMP_LAST_STAGE = 6


def _ramp():
    state = grove_get("ramp", {})
    seconds = state.get("seconds") if type(state.get("seconds")) is int and state.get("seconds") > 0 else 0
    return {"choice": state.get("choice") if state.get("choice") in ("on", "off") else "", "seconds": seconds}


def ramp_offer():
    """Only someone with a forest they have not touched yet, and no earlier record, is asked."""
    untouched = not runstate.total_replants and not any(p.clear_count for p in runstate.plots) and runstate.forest_tick < 60
    return untouched and not _ramp()["choice"] and not grove_get("explored", []) and not achievement_ledger


def ramp_choose(on):
    grove_set("ramp", {"choice": "on" if on else "off", "seconds": 0})


def ramp_stage():
    """How many steps of tools are showing (RAMP_LAST_STAGE means everything)."""
    state = _ramp()
    if state["choice"] != "on":
        return RAMP_LAST_STAGE
    return min(RAMP_LAST_STAGE, state["seconds"] // RAMP_STAGE_SECONDS)


def ramp_second():
    """One second of play with the page showing."""
    state = _ramp()
    if state["choice"] == "on" and ramp_stage() < RAMP_LAST_STAGE:
        state["seconds"] += 1
        grove_set("ramp", state)


def ramp_json():
    return json.dumps({"offer": ramp_offer(), "stage": ramp_stage(), "last": RAMP_LAST_STAGE})


# --- R4-PC-14: what the low-poly 3D view draws -----------------------------------------------------------------------
def view3d_json():
    cols = runstate.GRID_COLS
    return json.dumps({"cols": cols, "rows": -(-len(runstate.plots) // cols), "selected": runstate.selected_index, "plots": [{
        "index": p.index, "label": plot_coordinate_label(p.index), "state": p.state, "species": p.species or "standard",
        "grown": round(min(1.0, p.ticks_intact / MATURITY_TICKS), 2), "wild": p.has_wildlife(),
    } for p in runstate.plots if not p.blocked]})
