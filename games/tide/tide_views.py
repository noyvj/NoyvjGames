"""The data and actions behind the Desktop and phone views (coast-build.js, pc-tools.js, phone.js): the harbour map's
placement model and what those scripts read. Every call returns plain text, numbers or true/false, so nothing from
Python is held by the page."""

import json

import tide_runstate as runstate
from tide_almanac import planner_plan, render_planner
from tide_bridge import _clamped_int
from tide_chrome import announce
from tide_coasts import row_flood_threshold
from tide_handlers import _make_invest_handler
from tide_renderer import render
from tide_rules import (
    ADAPTATION_TIERS, COASTLINE_COLS, COASTLINE_ROWS, PLANNER_MAX_PER_CATEGORY, RETREAT_DAMAGE_CUT,
)

# A "stretch" is one column of the coastline grid, A to H. A placed unit is one bought Adaptation unit drawn on a
# stretch as a seawall or a wetland. Both count the same in every number the game works out; the choice is where and
# what the map shows.
STRETCH_NAMES = "ABCDEFGH"[:COASTLINE_COLS]
UNIT_KINDS = {"wall": "seawall", "wetland": "wetland"}


def placed_units():
    """[[stretch, kind], ...], never more than the Adaptation units actually owned."""
    owned = _clamped_int(runstate.state.capacity.get("adaptation"), 0, 10**4)
    return runstate.state.coast_units[:owned]


def _tier_for(units_owned):
    index = 0
    for i, tier in enumerate(ADAPTATION_TIERS):
        if units_owned >= tier["threshold"]:
            index = i
    return index


def _soak(tier_index):
    """The share of sea damage held back at this tier, with any managed retreat on top (as dampening_fraction does)."""
    tier = ADAPTATION_TIERS[tier_index]["dampening"]
    return 1 - (1 - tier) * (1 - RETREAT_DAMAGE_CUT * len(runstate.state.retreat_rows))


def view_plan_add():
    """Stages one more Adaptation unit in the planner's first season (nothing is spent) and opens the planner."""
    if runstate.watch_active:
        return False
    planner_plan[0]["adaptation"] = min(PLANNER_MAX_PER_CATEGORY, planner_plan[0]["adaptation"] + 1)
    runstate.planner_open = True
    render_planner()
    announce(f"Added to the planner: {planner_plan[0]['adaptation']} Adaptation in the next planned season.")
    return True


def view_data():
    state = runstate.state
    owned = _clamped_int(state.capacity.get("adaptation"), 0, 10**4)
    units = placed_units()
    unplaced = max(0, owned - len(units))
    after = _tier_for(owned if unplaced else owned + 1)
    now = state.current_tier_index()
    cost = state.invest_cost("adaptation")
    dry = [row_flood_threshold(r, state.coastline) for r in range(COASTLINE_ROWS) if not state.row_lost(r)]
    return json.dumps({
        "season": state.season, "funds": state.funds, "cost": cost, "affordable": state.funds >= cost,
        "allowed": bool(state.invest_allowed()), "units": units, "unplaced": unplaced, "owned": owned,
        "tier": now, "tier_name": ADAPTATION_TIERS[now]["name"], "tier_after": after,
        "tier_after_name": ADAPTATION_TIERS[after]["name"],
        "soak": round(_soak(now) * 100), "soak_after": round(_soak(after) * 100),
        "sea_level": state.sea_level, "next_flood": min(dry) if dry else None,
        "thresholds": [row_flood_threshold(r, state.coastline) for r in range(COASTLINE_ROWS)],
        "retreat_rows": list(state.retreat_rows), "rows_dry": state.rows_dry_count(),
        "watch": bool(runstate.watch_active), "scrubbed": runstate.scrub_season,
    })


def view_place(stretch, kind):
    """Puts one unit on a stretch. A unit already bought but not yet placed goes there for free; otherwise one is
    bought through the ordinary Invest button's handler (same price, same checks). True when something was placed."""
    if type(stretch) is not int or not 0 <= stretch < COASTLINE_COLS or kind not in UNIT_KINDS or runstate.watch_active:
        return False
    runstate.state.coast_units = placed_units()
    owned = runstate.state.capacity["adaptation"]
    if len(runstate.state.coast_units) >= owned:
        _make_invest_handler("adaptation")(None)
        if runstate.state.capacity["adaptation"] <= owned:
            return False
    runstate.state.coast_units.append([stretch, kind])
    render()
    announce(f"A {UNIT_KINDS[kind]} on stretch {STRETCH_NAMES[stretch]}. Funds {runstate.state.funds:.0f}.")
    return True


def view_lift(stretch):
    """Takes the newest unit off a stretch so it can go somewhere else. Nothing is refunded or lost."""
    if runstate.watch_active:
        return False
    units = placed_units()
    for i in range(len(units) - 1, -1, -1):
        if units[i][0] == stretch:
            del units[i]
            runstate.state.coast_units = units
            render()
            announce(f"Lifted one unit off stretch {STRETCH_NAMES[stretch]}. It can be placed again for free.")
            return True
    return False
