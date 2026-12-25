"""R4-GR-14: a fleet age timeline: when each plant type starts to risk breakdowns and when it is fully worn."""

import grid_runstate as runstate
from grid_deck import panel, para
from grid_rules import AGE_GRACE_PERIOD, PLANT_LABEL, PLANT_TYPES, WEAR_PERCENT_REFERENCE_AGE

TIMELINE_ROUNDS = 16
MARKS = (("ok", "·", "healthy"), ("risk", "▲", "can break down"), ("worn", "■", "fully worn"))


def phase(age):
    if age >= WEAR_PERCENT_REFERENCE_AGE:
        return 2
    return 1 if age > AGE_GRACE_PERIOD else 0


def fleet_timeline(state):
    """[{plant, age, risk_in, worn_in, cells}] for each standing type, assuming nothing is built or maintained."""
    out = []
    for plant_type in PLANT_TYPES:
        if state.plant_counts[plant_type] <= 0:
            continue
        age = state.plant_age[plant_type]
        cells = [phase(age + k) for k in range(TIMELINE_ROUNDS)]
        risk_in = next((k for k in range(200) if age + k > AGE_GRACE_PERIOD), 0)
        worn_in = next((k for k in range(200) if age + k >= WEAR_PERCENT_REFERENCE_AGE), 0)
        out.append({"plant": plant_type, "age": age, "risk_in": risk_in, "worn_in": worn_in, "cells": cells})
    return out


def cliff_warning(rows):
    """A sentence when two or more fleets wear out within three rounds of each other, soon."""
    soon = sorted((r for r in rows if r["worn_in"] < TIMELINE_ROUNDS), key=lambda r: r["worn_in"])
    for first in soon:
        group = [r for r in soon if 0 <= r["worn_in"] - first["worn_in"] <= 3]
        if len(group) > 1:
            names = " and ".join(PLANT_LABEL[r["plant"]] for r in group)
            return f"Retirement cliff: {names} are fully worn within a few rounds of each other, from round " \
                   f"{runstate.state.round_number + first['worn_in']}."
    return ""


def timeline_body():
    state = runstate.state
    rows = fleet_timeline(state)
    out = para(f"The next {TIMELINE_ROUNDS} rounds if you maintain nothing. " +
               ", ".join(f"{mark} {word}" for _key, mark, word in MARKS) + ". Maintaining takes rounds off an age.")
    if not rows:
        return out + para("Nothing is standing yet.")
    warning = cliff_warning(rows)
    if warning:
        out += para(warning, "callout")
    for row in rows:
        risk = "can break down now" if row["risk_in"] == 0 else f"risk starts in {row['risk_in']} round(s)"
        worn = "fully worn now" if row["worn_in"] == 0 else f"fully worn in {row['worn_in']} round(s)"
        bar = "".join(MARKS[c][1] for c in row["cells"])
        out += (f'<div class="deck-row"><strong>{PLANT_LABEL[row["plant"]]}</strong> (average age {row["age"]:.0f}): '
                f'{risk}, {worn}.<div class="deck-timeline" aria-hidden="true">{bar}</div></div>')
    return out


panel("timeline-panel", "deck-plants", "Fleet age timeline", timeline_body)
