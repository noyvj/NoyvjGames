"""What the Desktop tools (desktop-*.js) read, and the little per-round record behind the timeline strip. Reading
changes nothing."""

import json

import drift_runstate as runstate
from drift_ledger import strain_label
from drift_model_region import region
from drift_regional import neighbor_available
from drift_rules import CAPACITY_TYPES, LEDGER_MAX_ENTRIES, _finite_number
from drift_trendgraph import wellbeing_band
from drift_visuals import town_numbers

# [round, housing, services, infrastructure, community, total arrivals, arrivals covered]
TOWN_LOG_FIELDS = ("round", "housing", "services", "infrastructure", "community", "total_arrivals", "covered")


def town_log_state_fields():
    """Saved only once a round has resolved, so a fresh region's save is unchanged."""
    return {"town_log": [list(entry) for entry in region.town_log]} if region.town_log else {}


def load_town_log(saved):
    """An old save has no record: the timeline then starts at the next round played."""
    out = []
    for entry in saved if isinstance(saved, list) else []:
        if not isinstance(entry, list) or len(entry) != len(TOWN_LOG_FIELDS):
            continue
        values = [_finite_number(value, -1.0) for value in entry]
        if values[0] >= 1 and min(values) >= 0:
            out.append([int(values[0])] + values[1:])
    return out[-LEDGER_MAX_ENTRIES:]


def desk_json():
    """Everything the Desktop tools show: where the region stands, every recorded round, and the neighbour."""
    built = {entry[0]: dict(zip(TOWN_LOG_FIELDS, entry)) for entry in region.town_log}
    rows = []
    for row in region.ledger:
        frame = built.get(row["round"])
        capacities = {f"cap_{kind}": frame[kind] if frame else None for kind in CAPACITY_TYPES}
        rows.append({
            **row, **capacities, "level": strain_label(row["strain"]),
            "community": frame["community"] if frame else None,
            "capacity": sum(frame[k] for k in CAPACITY_TYPES) + frame["community"] if frame else None,
            "total_arrivals": frame["total_arrivals"] if frame else None,
            "covered": frame["covered"] if frame else None,
        })
    neighbor = runstate.neighbor
    wellbeing = region.wellbeing_score()
    return json.dumps({
        "rows": rows,
        "now": {
            "round": region.round_number, "capacity": region.total_capacity(), "strain": region.strain_fraction(),
            "level": region.strain_level(), "integrated": region.integrated_population,
            "pending": region.pending_population(), "wellbeing": wellbeing, "band": wellbeing_band(wellbeing),
        },
        "town": town_numbers(region),
        "arrivals_log": list(region.arrivals_log),
        "throughput": region.integration_this_round(),
        "neighbor": town_numbers(neighbor) if neighbor is not None else None,
        "neighbor_available": neighbor_available(),
    })
