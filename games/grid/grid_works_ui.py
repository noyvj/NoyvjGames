"""The "Plants and crews" panels (the deck-plants mount) and their notices."""

import grid_runstate as runstate
from grid_deck import btn, panel, para
from grid_works import (
    BIOMASS_CAPACITY, BIOMASS_EMISSIONS, BIOMASS_REFUND, BIOMASS_UPKEEP, REPOWER_FEE,
)


def repower_body():
    state = runstate.state
    out = para(
        "A middle path between keeping a coal plant and retiring it. Gas burns cleaner than coal in this game but is "
        f"still fossil. Biomass burns plant fuel: {BIOMASS_CAPACITY} capacity, {BIOMASS_CAPACITY * BIOMASS_EMISSIONS:g} "
        f"emissions and {BIOMASS_UPKEEP} funds of fuel a round. It is not counted as fossil, though people disagree about "
        "how clean burning wood is: it gives off smoke today, and new growth takes it back only over years."
    )
    out += para(f"Coal standing: {state.plant_counts['coal']}. Biomass standing: {state.biomass_units}.", "status-line")
    blocker = state.works_blocker()
    if blocker:
        return out + para(blocker)
    none = state.plant_counts["coal"] <= 0
    for target, label in (("gas", "Gas"), ("biomass", "Biomass")):
        fee = REPOWER_FEE[target]
        out += btn("repower", f"Coal to {label} ({fee})", target, none or state.funds < fee)
    out += btn("retire-biomass", f"Retire a biomass plant (+{BIOMASS_REFUND})", disabled=state.biomass_units <= 0)
    if state.works_message:
        out += para(state.works_message)
    return out


def _repower(arg, value):
    return runstate.state.repower_coal(arg)


def _retire_biomass(arg, value):
    return runstate.state.retire_biomass()


panel("repower-panel", "deck-plants", "Repower coal", repower_body,
      actions={"repower": _repower, "retire-biomass": _retire_biomass})
