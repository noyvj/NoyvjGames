"""Read-only views (and a few small actions) for the Desktop page's tools (desktop-*.js).

The page asks for JSON and draws it; every rule stays here. Names start with `desk_` because game.py collects every
module's names into one namespace."""

import copy
import json

import canopy_runstate as runstate
from canopy_clearcut import soil_dip_text
from canopy_expedition import expedition_payout_multiplier
from canopy_hazards import fires
from canopy_helpers import plot_coordinate_label
from canopy_rules import (
    ACCRUING_STATES, BARE, MATURITY_TICKS, REPLANTING, STATE_LABEL, VALID_ACTIONS,
)
from canopy_tend import _heart_tree_aura, _tendable, _tended_plot
from canopy_worldvars import HEART_TREE_AURA_BONUS, plot_notes, rival_claims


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
