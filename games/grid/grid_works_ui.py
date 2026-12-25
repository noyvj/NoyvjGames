"""The "Plants and crews" panels (the deck-plants mount) and their notices."""

import grid_runstate as runstate
from grid_deck import btn, panel, para
from grid_rules import PLANT_LABEL
from grid_works import (
    BIOMASS_CAPACITY, BIOMASS_EMISSIONS, BIOMASS_REFUND, BIOMASS_UPKEEP, CCS_EMISSIONS_CUT, CCS_FEE,
    CCS_OUTPUT_PENALTY, CCS_UPKEEP, REPOWER_FEE,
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


def capture_body():
    state = runstate.state
    out = para(
        f"Fit carbon capture to a coal or gas plant. In this game it cuts that plant's emissions by "
        f"{CCS_EMISSIONS_CUT * 100:.0f}%, uses {CCS_OUTPUT_PENALTY * 100:.0f}% of its output and costs {CCS_UPKEEP} "
        "funds a round. The plant still counts as fossil."
    )
    out += ("<h4>The case for</h4><ul><li>It cuts much of the smoke from plants that already stand.</li>"
            "<li>The plant keeps giving steady power, and its workers keep their jobs.</li></ul>"
            "<h4>The case against</h4><ul><li>It burns some of its own output and costs money to run.</li>"
            "<li>The captured gas has to stay stored for a very long time.</li>"
            "<li>Some say it gives fossil fuels a longer life than they should have.</li></ul>")
    blocker = state.works_blocker()
    if blocker:
        return out + para(blocker)
    for plant_type, fee in CCS_FEE.items():
        fitted, count = state.ccs_fitted(plant_type), state.plant_counts[plant_type]
        out += para(f"{PLANT_LABEL[plant_type]}: {fitted} of {count} fitted.", "status-line")
        out += btn("capture", f"Fit capture to a {PLANT_LABEL[plant_type]} plant ({fee})", plant_type,
                   fitted >= count or state.funds < fee)
    return out


def _capture(arg, value):
    return runstate.state.retrofit_capture(arg)


panel("capture-panel", "deck-plants", "Carbon capture", capture_body, actions={"capture": _capture})
