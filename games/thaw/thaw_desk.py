"""R4-THPC: one read-only JSON snapshot of the run for the Desktop-only windows (pc-*.js). It changes nothing."""

import json

import thaw_runstate as runstate
from thaw_model import invest_cost, region, region_b, region_c, region_d
from thaw_rules import CATEGORIES, MELT_THRESHOLD
from thaw_sciencelog import log_kind, science_log

_REGIONS = (("a", region), ("b", region_b), ("c", region_c), ("d", region_d))


def _aligned(values, length):
    """The last `length` readings, with None in front for rounds an older save never recorded."""
    values = list(values)[-length:] if length else []
    return [None] * (length - len(values)) + values


def desk_data():
    regions = {}
    for key, r in _REGIONS:
        temps = list(r.temperature_history)
        regions[key] = {
            "temp": temps,
            "damp": _aligned(r.dampening_history, len(temps)),
            "accel": _aligned(r.acceleration_history, len(temps)),
            "start": r.start_temperature,
            "melt": r.melt_started_round,
            "funds": r.funds,
            "units": dict(r.capacity),
        }
    return json.dumps({
        "round": region.round_number,
        "unit": runstate.temp_unit,
        "threshold": MELT_THRESHOLD,
        "dShown": bool(runstate.worst_case_region_revealed),
        "regions": regions,
        "cost": {category: invest_cost(category) for category in CATEGORIES},
        "runOver": bool(runstate.run_over),
        "bank": runstate.carbon_bank,
        "ledger": [list(entry) for entry in runstate.carbon_ledger],
        "log": [
            {"region": e["region"], "round": e["round"], "text": e["text"], "kind": log_kind(e), "pinned": bool(e.get("pinned"))}
            for e in science_log
        ],
    }, separators=(",", ":"))
