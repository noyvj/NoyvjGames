"""GG-3: Station upgrades. Every finished ladder run or Cold Case earns 1 research credit; four permanent, Thaw-only
upgrades cost 1, 2, 2 and 3, any order, and refunding one gives its credits back. Credits and upgrades live on this
device (localStorage), like the ladder medals. With nothing owned no number and no screen changes. Only the starter
dampening changes the numbers: it is fixed when a run starts, saved with the run (`station_dampening`), left out of
ladder runs, Cold Cases and sandboxes, and a run that has it is unranked. Drawn by station.js (shared/skill-tree.js)."""

import json

import thaw_runstate as runstate
from thaw_bridge import _escape, _read_local_storage_item, _write_local_storage_item
from thaw_model import base_rise_per_round, feedback_rate, previews_hidden, region, region_b, region_c, warming_scale
from thaw_rules import CRITICAL_ACCELERATION_FACTOR, MELT_THRESHOLD

STATION_STORAGE_KEY = "thaw_station_v1"
STATION_DAMPENING = 0.04
STATION_TREE = {
    "id": "thaw-station", "title": "Research upgrades", "currency": "research credits",
    "branches": [{"id": "instruments", "title": "Instruments"}, {"id": "operations", "title": "Operations"}],
    "nodes": [
        {"id": "early-warning", "branch": "instruments", "cost": 1, "label": "Early warning",
         "description": "A station desk card says, up to two rounds ahead, which region is about to start melting or turn "
                        "critical at its current protection."},
        {"id": "starter-dampening", "branch": "operations", "cost": 2, "label": "Starter dampening",
         "description": f"New runs start with {STATION_DAMPENING * 100:.0f}% feedback dampening in Regions A to C. "
                        "Those runs are unranked. Not used in ladder runs or Cold Cases."},
        {"id": "steady-preset", "branch": "operations", "cost": 2, "label": "Fourth preset: Steady",
         "description": "Regions B and C get a preset that splits spending evenly between Output and Permafrost Preservation."},
        {"id": "wide-graph", "branch": "instruments", "cost": 3, "label": "Wider mini-graphs",
         "description": "The small temperature graphs are drawn twice as wide."},
    ],
}
_COST = {n["id"]: n["cost"] for n in STATION_TREE["nodes"]}
_MANAGED = (region, region_b, region_c)


def station_state():
    """(credits ever earned, owned upgrade ids). Anything unreadable, unknown or unaffordable is dropped."""
    try:
        raw = json.loads(_read_local_storage_item(STATION_STORAGE_KEY) or "{}")
        earned, saved = raw.get("earned", 0), raw.get("owned", [])
    except (ValueError, TypeError, AttributeError):
        return 0, []
    if type(earned) is not int or not 0 <= earned <= 1_000_000 or not isinstance(saved, list):
        return 0, []
    owned, left = [], earned
    for key, cost in _COST.items():
        if key in saved and cost <= left:
            owned.append(key)
            left -= cost
    return earned, owned


def _store(earned, owned):
    _write_local_storage_item(STATION_STORAGE_KEY, json.dumps({"earned": earned, "owned": owned}))


def station_owns(key):
    return key in station_state()[1]


def research_credits():
    earned, owned = station_state()
    return earned - sum(_COST[k] for k in owned)


def award_research_credit():
    """One credit for a finished ladder run or Cold Case (not for a sandbox or a friend's run)."""
    if runstate.sandbox is not None:
        return False
    earned, owned = station_state()
    _store(earned + 1, owned)
    return True


def buy_station_node(key):
    key = str(key)
    earned, owned = station_state()
    if key not in _COST or key in owned or _COST[key] > research_credits():
        return False
    _store(earned, owned + [key])
    sync_station()
    return True


def refund_station_node(key):
    earned, owned = station_state()
    if str(key) not in owned:
        return False
    _store(earned, [k for k in owned if k != str(key)])
    sync_station()
    return True


def refund_station_all():
    earned, owned = station_state()
    _store(earned, [])
    sync_station()
    return bool(owned)


# ---- the starter dampening ----------------------------------------------------------------------
def _fresh():
    return not runstate.run_over and all(r.round_number == 1 and not sum(r.capacity.values()) for r in _MANAGED)


def dampening_on():
    return runstate.station_run and runstate.challenge is None and runstate.sandbox is None


def sync_station():
    """Called on every redraw: an untouched run follows what is owned now; a run in progress keeps what it started with."""
    if _fresh():
        runstate.station_run = station_owns("starter-dampening")
    amount = STATION_DAMPENING if dampening_on() else 0.0
    for r in _MANAGED:
        r.station_dampening = amount


# ---- the early warning --------------------------------------------------------------------------
def outlook(r):
    """What the next two rounds bring at the region's current protection: [(rounds ahead, temperature, acceleration)]."""
    def rise(temperature, round_number):
        bonus = max(0.0, temperature - MELT_THRESHOLD) * feedback_rate() * r.carbon_density * warming_scale()
        base = base_rise_per_round(round_number)
        return base, bonus * (1 - r.effective_dampening_fraction())

    temperature, rows = r.temperature, []
    for ahead in (1, 2):
        temperature += sum(rise(temperature, r.round_number + ahead - 1))
        base, bonus = rise(temperature, r.round_number + ahead)
        rows.append((ahead, temperature, (base + bonus) / base))
    return rows


def station_warnings():
    lines = []
    for label, r in zip("ABC", _MANAGED):
        rows = outlook(r)
        melt = next((n for n, t, _ in rows if t >= MELT_THRESHOLD), None) if not r.is_melting() else None
        critical = next((n for n, _, a in rows if a >= CRITICAL_ACCELERATION_FACTOR), None) if not r.is_critical() else None
        for ahead, what in ((melt, "starts melting"), (critical, "turns critical")):
            if ahead is not None:
                lines.append(f"Region {label} {what} {'next round' if ahead == 1 else 'in 2 rounds'} at its current protection.")
    return lines


def station_warning_html():
    """The station desk card (only with the upgrade, never where previews are hidden)."""
    if not station_owns("early-warning") or runstate.run_over or previews_hidden():
        return ""
    lines = station_warnings()
    if not lines:
        return ""
    body = "".join(f'<p class="comparison-message">{_escape(line)}</p>' for line in lines)
    return f'<div class="desk-card"><p class="meter-label">Early warning (station upgrade)</p>{body}</div>'


def station_view():
    earned, owned = station_state()
    note = "Finish a ladder run or a Cold Case to earn 1 research credit."
    if "starter-dampening" in owned and not runstate.station_run:
        note += " Starter dampening begins with your next new game."
    elif dampening_on():
        note += " This run has the starter dampening, so it is unranked."
    return {"tree": STATION_TREE, "owned": owned, "earned": earned, "note": note}
