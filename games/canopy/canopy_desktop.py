"""Read-only views (and a few small actions) for the Desktop page's tools (desktop-*.js).

The page asks for JSON and draws it; every rule stays here. Names start with `desk_` because game.py collects every
module's names into one namespace."""

import copy
import json

import canopy_runstate as runstate
from canopy_clearcut import soil_dip_text
from canopy_contracts import _contract_progress, contract_text
from canopy_expedition import expedition_payout_multiplier
from canopy_fog import in_mist
from canopy_hazards import fires
from canopy_helpers import plot_coordinate_label
from canopy_rules import (
    ACCRUING_STATES, BARE, MATURITY_TICKS, REPLANTING, SPECIES, SPECIES_MANGROVE, SPECIES_STANDARD,
    STATE_LABEL, VALID_ACTIONS,
)
from canopy_tend import _heart_tree_aura, _tendable, _tended_plot
from canopy_worldvars import (
    CHALLENGE_NONE, HEART_TREE_AURA_BONUS, _report_history, _value_history, contract_board, plot_notes, rival_claims,
    season_frames,
)


def desk_index(index):
    """A whole-grid index of a real plot from whatever the page sends, or None."""
    if isinstance(index, bool) or not isinstance(index, (int, float)) or index != index:
        return None
    index = int(index)
    if not 0 <= index < len(runstate.plots) or runstate.plots[index].blocked:
        return None
    return index


def desk_select(index):
    """Selects a plot with none of a click's side effects (no seedling catch, no poacher drive-off). The page
    calls render() afterwards."""
    index = desk_index(index)
    if index is None:
        return False
    runstate.selected_index = index
    return True


def desk_next_gain(plot):
    """What the plot's standing value will add on the next tick: a throwaway copy runs the real accrual, so the
    number can never drift from the game's own rules."""
    gain = copy.copy(plot).accrue_tick()
    if gain > 0 and plot.index in _heart_tree_aura():
        gain += gain * HEART_TREE_AURA_BONUS
    return gain


def desk_stage(plot):
    """One plain line for how far along the plot is."""
    if plot.state == BARE:
        return "Bare soil, ready to replant"
    percent = int(round(plot.maturity_fraction() * 100))
    if plot.state == REPLANTING:
        return f"Recovering: {percent}% done, {plot.replant_ticks_remaining} ticks to go"
    if percent >= 100:
        return "Fully mature"
    return f"{'Young' if percent < 34 else 'Growing'}: {percent}% of the way to mature ({MATURITY_TICKS} ticks)"


def desk_click_effect(plot):
    """What a click on this plot does right now."""
    seedling = runstate.golden_seedling
    if seedling is not None and seedling["plot"] == plot.index:
        return "Click catches the golden seedling and selects the plot."
    if plot.state == BARE:
        if plot.index in rival_claims:
            return "Click selects it. It is under a mining claim, so it cannot be planted yet."
        return "Click selects it; then Replant starts it growing again."
    if plot.index == runstate.heart_tree_index:
        return "Click selects it. The Heart Tree is never felled."
    payout = plot.value * expedition_payout_multiplier()
    if plot.state == REPLANTING:
        return "Click selects it; it can be tended while it recovers."
    return f"Click selects it; then Clear would bank {payout:.1f} income."


def desk_card(plot):
    if in_mist(plot):  # R4-PC-7: the card keeps the mist's secret
        hidden = "Hidden in mist"
        return {"index": plot.index, "label": plot_coordinate_label(plot.index), "state": hidden, "age": hidden,
                "gain": hidden, "value": hidden, "soil": hidden, "stage": "Tend a plot beside it to clear the mist",
                "click": "Click selects it. Every action still works.", "note": plot_notes.get(plot.index, "")}
    standing = plot.state in ACCRUING_STATES
    return {
        "index": plot.index,
        "label": plot_coordinate_label(plot.index),
        "state": STATE_LABEL[plot.state],
        "age": f"{plot.ticks_intact} ticks standing" if standing else "No standing tree",
        "gain": f"+{desk_next_gain(plot):.2f} value next tick" if standing else "No value growing",
        "value": f"{plot.value:.1f}",
        "soil": f"{int(round(plot.productivity_multiplier() * 100))}%" + (f", {soil_dip_text(plot)}" if plot.soil_dip_ticks > 0 else ""),
        "stage": desk_stage(plot),
        "click": desk_click_effect(plot),
        "note": plot_notes.get(plot.index, ""),
    }


def desk_plot_card_json(index):
    index = desk_index(index)
    return json.dumps(None if index is None else desk_card(runstate.plots[index]))


# --- R4-CAPC-2: the minimap ---------------------------------------------------------------------

def desk_plot_kind(plot):
    """One word for a plot's health: open, burning, bare, replanting, mature or standing."""
    if plot.blocked:
        return "open"
    if plot.index in fires:
        return "burning"
    if in_mist(plot):
        return "mist"
    if plot.state == BARE:
        return "bare"
    if plot.state == REPLANTING:
        return "replanting"
    return "mature" if plot.maturity_fraction() >= 1.0 else "standing"


def desk_minimap_json():
    return json.dumps({"cols": runstate.GRID_COLS, "cells": [
        {"kind": desk_plot_kind(p), "soil": int(round(p.productivity_multiplier() * 100))} for p in runstate.plots
    ]})


# --- R4-CAPC-3: the right-click menu ------------------------------------------------------------

def desk_menu_json(index):
    """Which menu entries can act on the plot right now."""
    index = desk_index(index)
    if index is None:
        return json.dumps(None)
    plot = runstate.plots[index]
    seedling = runstate.golden_seedling
    return json.dumps({
        "label": plot_coordinate_label(index),
        "tend": _tendable(plot) and _tended_plot() is None and runstate.tend_cooldown_ticks <= 0,
        "golden": seedling is not None and seedling["plot"] == index,
        "clear": "clear" in VALID_ACTIONS[plot.state] and index != runstate.heart_tree_index,
        "replant": "replant" in VALID_ACTIONS[plot.state],
        "adopted": runstate.adopted_plot_index == index,
    })


# --- R4-CAPC-5: the contracts tray --------------------------------------------------------------

def desk_contract_plot(type_id):
    """(plot index or None, a few words saying why that plot) for a contract of this type."""
    plots = [p for p in runstate.plots if not p.blocked]
    standing = [p for p in plots if p.state in ACCRUING_STATES]
    pick, why = None, "No single plot for this one"
    if type_id in ("replant", "standing"):
        pick, why = next((p for p in plots if p.state == BARE), None), "a bare plot to plant"
    elif type_id == "mature":
        young = [p for p in standing if p.maturity_fraction() < 1.0]
        pick, why = max(young, key=lambda p: (p.maturity_fraction(), -p.index), default=None), "closest to maturity"
    elif type_id == "wildlife":
        quiet = [p for p in standing if not p.has_wildlife()]
        pick, why = max(quiet, key=lambda p: (p.biodiversity, -p.index), default=None), "closest to having wildlife"
    elif type_id == "tend":
        ready = [p for p in plots if _tendable(p)]
        pick, why = min(ready, key=lambda p: (p.maturity_fraction(), p.index), default=None), "a young plot to tend"
    elif type_id == "seedling":
        seedling = runstate.golden_seedling
        pick = None if seedling is None else runstate.plots[seedling["plot"]]
        why = "the golden seedling is here" if pick else "No golden seedling right now"
    elif type_id in ("decline", "accept", "trust"):
        request = runstate.pending_stakeholder_request
        pick = None if request is None else runstate.plots[request["plot_index"]]
        why = "the plot the community is asking about" if pick else "No request waiting"
    if pick is None:
        if type_id in ("replant", "standing"):
            why = "No bare plot to plant"
        return None, why if why.startswith("No ") else "No plot fits right now"
    return pick.index, why


def desk_contract_tray_json():
    if runstate.current_challenge != CHALLENGE_NONE:
        return json.dumps({"closed": True, "rows": []})
    rows = []
    for contract in contract_board:
        index, why = desk_contract_plot(contract["type"])
        rows.append({
            "text": contract_text(contract),
            "progress": max(0, min(contract["target"], _contract_progress(contract))),
            "target": contract["target"],
            "plot": index,
            "label": None if index is None else plot_coordinate_label(index),
            "why": why,
        })
    return json.dumps({"closed": False, "rows": rows})


# --- R4-CAPC-6: the seasons scrub bar -----------------------------------------------------------

def desk_season_frames_json():
    """The saved end-of-season snapshots that match the grid on screen, oldest first."""
    size = runstate.GRID_ROWS * runstate.GRID_COLS
    return json.dumps([
        {"n": f["n"], "label": f.get("label", ""), "cells": f["cells"]}
        for f in season_frames if f.get("cols") == runstate.GRID_COLS and len(f.get("cells", "")) == size
    ])


# --- R4-CAPC-8: the Seed Vault tray -------------------------------------------------------------
# A seedling lifted out of a replanting plot, kept until it is planted on a bare one. Moving one is never a new
# replant (nothing counts twice), and it keeps the ticks it had left.

SEED_TRAY_SLOTS = 3
seed_tray = []  # [{"species": id or None, "ticks": ticks still to recover}], saved as "seed_tray" when not empty


def desk_seed_name(species):
    return SPECIES[species]["label"] if species in SPECIES else SPECIES[SPECIES_STANDARD]["label"]


def desk_seed_tray_json():
    selected = desk_index(runstate.selected_index)
    return json.dumps({
        "slots": SEED_TRAY_SLOTS,
        "seeds": [{"name": desk_seed_name(s["species"]), "ticks": s["ticks"]} for s in seed_tray],
        "can_store": selected is not None and runstate.plots[selected].state == REPLANTING and len(seed_tray) < SEED_TRAY_SLOTS,
    })


def desk_store_seed(index):
    """Lifts the seedling out of a replanting plot into the tray. Returns a sentence saying what happened."""
    index = desk_index(index)
    if index is None or runstate.survey_mode:
        return "Nothing to store right now."
    plot = runstate.plots[index]
    if plot.state != REPLANTING:
        return "Only a replanting plot has a seedling to lift."
    if len(seed_tray) >= SEED_TRAY_SLOTS:
        return f"The tray is full ({SEED_TRAY_SLOTS} seedlings)."
    seed_tray.append({"species": plot.species, "ticks": max(1, plot.replant_ticks_remaining)})
    plot.state = BARE
    plot.species = None
    plot.replant_ticks_remaining = 0
    plot.partner_share = 0.0
    plot.tend_ticks_left = 0
    _forget_undo(index)
    return f"Stored the seedling from {plot_coordinate_label(index)}."


def desk_plant_seed(slot, index):
    """Plants a stored seedling on a bare plot. Returns a sentence saying what happened."""
    index = desk_index(index)
    if isinstance(slot, bool) or not isinstance(slot, (int, float)) or not 0 <= int(slot) < len(seed_tray):
        return "That tray space is empty."
    if index is None or runstate.survey_mode:
        return "Select a bare plot first."
    seed = seed_tray[int(slot)]
    plot = runstate.plots[index]
    if not plot.replant(species=seed["species"]):
        return "A stored seedling can only be planted on a bare plot you are free to use."
    plot.replant_ticks_remaining = min(plot.replant_ticks_remaining, seed["ticks"])
    seed_tray.pop(int(slot))
    _forget_undo(index)
    return f"Planted the seedling on {plot_coordinate_label(index)}."


def _forget_undo(index):
    """An Undo clear for this plot would write over the move, so it goes."""
    if runstate._undo_snapshot is not None and runstate._undo_snapshot["plot"] == index:
        runstate._undo_snapshot = None


def desk_seed_state_fields():
    return {"seed_tray": [dict(s) for s in seed_tray]} if seed_tray else {}


def desk_load_seeds(data):
    """A save is authoritative: no key (or a damaged one) means an empty tray."""
    seed_tray.clear()
    saved = data.get("seed_tray")
    for seed in saved if isinstance(saved, list) else []:
        if len(seed_tray) >= SEED_TRAY_SLOTS or not isinstance(seed, dict):
            continue
        ticks, species = seed.get("ticks"), seed.get("species")
        if isinstance(ticks, bool) or not isinstance(ticks, int) or not 1 <= ticks <= 10 ** 4:
            continue
        known = isinstance(species, str) and species in SPECIES and species not in (SPECIES_STANDARD, SPECIES_MANGROVE)
        seed_tray.append({"species": species if known else None, "ticks": ticks})


# --- R4-CAPC-9: the wide-screen graphs ----------------------------------------------------------

def desk_series_json():
    """The last couple of minutes of income, biodiversity and relations, one point per tick."""
    return json.dumps({
        "income": [round(income, 1) for income, _standing in _value_history],
        "biodiversity": [round(row[0], 2) for row in _report_history],
        "relations": [row[2] for row in _report_history],
    })
