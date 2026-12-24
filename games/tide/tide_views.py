"""The data and actions behind the Desktop and phone views (coast-build.js, pc-tools.js, phone.js): the harbour map's
placement model and what those scripts read. Every call returns plain text, numbers or true/false, so nothing from
Python is held by the page."""

import html
import json

import tide_runstate as runstate
from tide_almanac import planner_plan, project_plan, render_planner
from tide_bridge import _clamped_int, _read_local_storage_item, _write_local_storage_item
from tide_chrome import announce
from tide_coasts import coast_meter_max, row_flood_threshold
from tide_graphs import SPARKLINE_HEIGHT, SPARKLINE_WIDTH, _crosshair_attr, _poly_points, _xy
from tide_handlers import _make_invest_handler
from tide_renderer import render
from tide_rules import (
    ADAPTATION_TIERS, CATEGORIES, COASTLINE_COLS, COASTLINE_ROWS, FISH_DAMAGE_SCALE, PLANNER_MAX_PER_CATEGORY,
    PLANNER_MAX_SEASONS, PLANNER_MIN_SEASONS, RETREAT_DAMAGE_CUT,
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


def view_health():
    """One word for how the harbour is doing (the calm mode shows no numbers)."""
    state = runstate.state
    fish = state.fish_yield_multiplier()
    dry = state.rows_dry_count() / max(1, len(state.coastline))
    if fish >= 0.9 and dry >= 0.65:
        return "Thriving"
    if fish >= 0.7 and dry >= 0.5:
        return "Steady"
    if fish >= 0.4 and dry >= 0.3:
        return "Strained"
    return "Struggling"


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
        "baseline_season": state.baseline_season, "baseline_sea": state.baseline_sea_level,
        "acidity": state.acidity, "fish_yield": state.fish_yield_multiplier(),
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


# ---- Season by season: what happened and what was bought -----------------------------------------------------
BOUGHT_NAMES = ("Output", "Acidity Reduction", "Adaptation")


def _bought(season):
    """[output, reduction, adaptation] bought in a resolved season, or None when this run has no record of it."""
    back = runstate.state.season - season
    log = runstate.state.season_buys
    return list(log[-back]) if 1 <= back <= len(log) else None


def _in_force(season):
    """The capacity that was working when a season resolved: today's, less everything bought since."""
    back = runstate.state.season - season
    log = runstate.state.season_buys
    if back < 1 or back - 1 > len(log):
        return None
    later = log[len(log) - (back - 1):]
    return [
        max(0, _clamped_int(runstate.state.capacity.get(c), 0, 10**4) - runstate.state.buys_now[i] - sum(r[i] for r in later))
        for i, c in enumerate(CATEGORIES)
    ]


def season_history():
    """One dict per resolved season the ledger holds, oldest first."""
    state = runstate.state
    snaps = {x[0]: x for x in state.season_snapshots}
    incomes = {row[0]: row[1] for row in state.income_log}
    out = []
    for entry in state.season_ledger:
        season = entry["season"]
        snap, before = snaps.get(season), snaps.get(season - 1)
        sea = snap[1] if snap else None
        previous = before[1] if before else (0.0 if season == 1 else None)
        index = season - 1
        history = state.acidity_history
        out.append(dict(
            entry, sea=sea, rise=None if sea is None or previous is None else round(sea - previous, 1),
            acidity_change=round(history[index] - (history[index - 1] if index else 0.0), 2) if index < len(history) else None,
            bought=_bought(season), in_force=_in_force(season), retreat=list(snap[3]) if snap else [],
            income=incomes.get(season),
        ))
    return out


def view_history():
    return json.dumps(season_history())


def bought_text(bought):
    if bought is None:
        return "no record of what was bought"
    parts = [f"{n} {name}" for n, name in zip(bought, BOUGHT_NAMES) if n]
    return "bought " + ", ".join(parts) if parts else "bought nothing"


def _sea_line(row):
    if row["sea"] is None:
        return f"Season {row['season']}: sea level not recorded."
    rise = f", up {row['rise']:g}" if row["rise"] is not None else ""
    soak = round(ADAPTATION_TIERS[row["tier"]]["dampening"] * 100)
    return (
        f"Season {row['season']}: sea level {row['sea']:g}{rise}. No choice of yours moves the sea. Your choices set "
        f"the damage: {ADAPTATION_TIERS[row['tier']]['name']} held back {soak}%, leaving {row['damage']:.1f}. "
        f"That season you {bought_text(row['bought'])}."
    )


def _acidity_line(row):
    change = row["acidity_change"]
    moved = "" if change is None else (f", up {change:g}" if change > 0 else f", down {-change:g}" if change < 0 else ", unchanged")
    force = row["in_force"]
    work = f" Working then: {force[0]} Output pushing it up, {force[1]} Acidity Reduction pulling it down." if force else ""
    lag = runstate.state._effective_fish_lag()
    return (
        f"Season {row['season']}: acidity {row['acidity']:.1f}{moved}. You {bought_text(row['bought'])}.{work} "
        f"The fish feel this in Season {row['season'] + lag}."
    )


def _fish_line(row):
    lag = runstate.state._effective_fish_lag()
    cause = row["season"] - lag + 1
    text = f"Season {row['season']}: fishing yield {row['fish_yield'] * 100:.0f}% going into the next season. "
    if cause < 1 or cause > len(runstate.state.acidity_history):
        return text + "No earlier acidity has arrived yet."
    return text + (
        f"It comes from the acidity of Season {cause} ({runstate.state.acidity_history[cause - 1]:.1f}), "
        f"when you {bought_text(_bought(cause))}."
    )


GRAPHS = {
    # kind: (ledger key, colour, readout, label)
    "sea": ("sea", "#4aa3df", _sea_line, "Sea level"),
    "acidity": ("acidity", "#b06fd6", _acidity_line, "Ocean acidity"),
    "fish": ("fish_yield", "#4c9c6e", _fish_line, "Fishing yield"),
}


def view_graph(kind):
    """One full-history SVG line with a readout per season (ui.js draws the crosshair), or "" before two seasons."""
    if kind not in GRAPHS:
        return ""
    key, colour, line_of, label = GRAPHS[kind]
    rows = [r for r in season_history() if r[key] is not None]
    if len(rows) < 2:
        return ""
    state = runstate.state
    top = {"sea": coast_meter_max(state.coastline), "acidity": FISH_DAMAGE_SCALE, "fish": 1.0}[kind]
    top = max([top] + [r[key] for r in rows])
    step = SPARKLINE_WIDTH / (len(rows) - 1)
    guides = ""
    if kind == "sea":  # a dashed line at each level that floods a row
        for row in range(COASTLINE_ROWS):
            y = SPARKLINE_HEIGHT * (1 - row_flood_threshold(row, state.coastline) / top)
            guides += (f'<line x1="0" y1="{y:.1f}" x2="{SPARKLINE_WIDTH}" y2="{y:.1f}" stroke="#d8c088" '
                       f'stroke-width="0.5" stroke-dasharray="2 3"><title>Row {row + 1} floods here</title></line>')
    return (
        f'<svg viewBox="0 0 {SPARKLINE_WIDTH} {SPARKLINE_HEIGHT}" preserveAspectRatio="none" '
        f'class="acidity-fish-sparkline" role="img" tabindex="0"{_crosshair_attr([line_of(r) for r in rows])} '
        f'aria-label="{label} by season. Left and right arrow keys read each season.">{guides}'
        f'<polyline points="{_poly_points(_xy([r[key] for r in rows], step, top))}" fill="none" stroke="{colour}" '
        f'stroke-width="2" vector-effect="non-scaling-stroke"/></svg>'
    )


# ---- Named planner layouts ("plans"): kept on this device, not in a save ------------------------------------------
PLANS_KEY = "tide-plans-v1"
PLANS_LIMIT = 12
PLAN_NAME_MAX = 24


def load_plans():
    """[{"name", "length", "plan": [[output, reduction, adaptation], ...]}], with anything damaged left out."""
    try:
        raw = json.loads(_read_local_storage_item(PLANS_KEY) or "[]")
    except (ValueError, TypeError):
        return []
    out = []
    for item in raw if isinstance(raw, list) else []:
        if not (isinstance(item, dict) and isinstance(item.get("name"), str) and isinstance(item.get("plan"), list)):
            continue
        rows = [
            [_clamped_int(n, 0, PLANNER_MAX_PER_CATEGORY) for n in row]
            for row in item["plan"][:PLANNER_MAX_SEASONS] if isinstance(row, list) and len(row) == len(CATEGORIES)
        ]
        if len(rows) == PLANNER_MAX_SEASONS:
            length = _clamped_int(item.get("length"), PLANNER_MIN_SEASONS, PLANNER_MAX_SEASONS)
            out.append({"name": item["name"][:PLAN_NAME_MAX], "length": length, "plan": rows})
    return out[:PLANS_LIMIT]


def _store_plans(plans):
    _write_local_storage_item(PLANS_KEY, json.dumps(plans, separators=(",", ":")))


def _find_plan(name):
    return next((p for p in load_plans() if p["name"] == name), None)


def view_plan_names():
    return json.dumps([p["name"] for p in load_plans()])


def view_plan_save(name):
    """Saves the staged plan under a name (the same name overwrites). Returns the name used, or "" when full."""
    plans = load_plans()
    name = " ".join(str(name).split())[:PLAN_NAME_MAX] or f"Plan {len(plans) + 1}"
    entry = {"name": name, "length": runstate.planner_length,
             "plan": [[row[c] for c in CATEGORIES] for row in planner_plan]}
    for i, old in enumerate(plans):
        if old["name"] == name:
            plans[i] = entry
            break
    else:
        if len(plans) >= PLANS_LIMIT:
            return ""
        plans.append(entry)
    _store_plans(plans)
    return name


def view_plan_load(name):
    saved = _find_plan(name)
    if saved is None:
        return False
    for row, values in zip(planner_plan, saved["plan"]):
        row.update(zip(CATEGORIES, values))
    runstate.planner_length = saved["length"]
    render_planner()
    return True


def view_plan_delete(name):
    plans = load_plans()
    kept = [p for p in plans if p["name"] != name]
    if len(kept) == len(plans):
        return False
    _store_plans(kept)
    return True


def _plan_column(title, plan, length):
    points = project_plan(plan, length)
    rows = []
    for i, p in enumerate(points[1:]):
        buys = "/".join(str(plan[i][c]) for c in CATEGORIES)
        rows.append(
            f"<tr><th scope='row'>{p['season'] - 1}</th><td>{buys}</td><td>{p['funds']:.0f}</td>"
            f"<td>{p['acidity']:.1f}</td><td>{p['fish_yield'] * 100:.0f}%</td><td>{p['rows_dry']}</td></tr>"
        )
    end = points[-1]
    return (
        f"<section class='tide-plan-column'><h3>{html.escape(title)}</h3><table class='ledger-table'>"
        "<thead><tr><th scope='col'>Season</th><th scope='col'>Buys O/R/A</th><th scope='col'>Funds</th>"
        "<th scope='col'>Acidity</th><th scope='col'>Fish</th><th scope='col'>Dry</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table><p>Ends with {end['funds']:.0f} funds, acidity "
        f"{end['acidity']:.1f}, {end['rows_dry']} rows dry.</p></section>"
    )


def view_plan_compare(name):
    """The staged plan beside a saved one, both projected from today. "" when the saved plan is gone."""
    saved = _find_plan(name)
    if saved is None:
        return ""
    other = [dict(zip(CATEGORIES, row)) for row in saved["plan"]]
    return (_plan_column("On the planner now", planner_plan, runstate.planner_length)
            + _plan_column(f"Saved: {name}", other, saved["length"]))
