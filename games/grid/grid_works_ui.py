"""The "Plants and crews" panels (the deck-plants mount) and their notices."""

import grid_runstate as runstate
from grid_deck import btn, panel, para
from grid_rules import PLANT_LABEL
from grid_works import (
    BIOMASS_CAPACITY, BIOMASS_EMISSIONS, BIOMASS_REFUND, BIOMASS_UPKEEP, CCS_EMISSIONS_CUT, CCS_FEE,
    CCS_OUTPUT_PENALTY, CCS_UPKEEP, LEGACY, COMMUNITY_MAX_SETS, COMMUNITY_PER_ROUND, COMMUNITY_SET_CAPACITY, COMMUNITY_SET_COST,
    REPOWER_FEE,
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


def community_body():
    state = runstate.state
    out = para(
        f"Neighbours put panels on their roofs. Each set costs {COMMUNITY_SET_COST} and ends up giving "
        f"{COMMUNITY_SET_CAPACITY} clean capacity; up to {COMMUNITY_PER_ROUND} comes online per round. A small, low-risk "
        "way to start on renewables when funds are short. Rooftop sets never wear out."
    )
    out += para(f"Sets bought: {state.community_sets}. Online: {state.community_online:g} capacity. "
                f"Still coming: {state.community_waiting():g}.", "status-line")
    blocker = state.works_blocker()
    if blocker:
        return out + para(blocker)
    return out + btn("community-buy", f"Buy a rooftop set ({COMMUNITY_SET_COST})",
                     disabled=state.funds < COMMUNITY_SET_COST or state.community_sets >= COMMUNITY_MAX_SETS)


def _community(arg, value):
    return runstate.state.buy_community_solar()


panel("community-panel", "deck-plants", "Community solar", community_body, actions={"community-buy": _community})


def legacy_body():
    state = runstate.state
    out = para("Some costs outlive a plant. With this on, retiring one adds a small cost each round while its site is "
               "cleaned up. Off by default. The amounts are this game's own.")
    out += btn("legacy-toggle", "Legacy costs: ON" if state.legacy_on else "Legacy costs: OFF", pressed=state.legacy_on)
    out += "<ul>" + "".join(
        f"<li>{PLANT_LABEL[t]}: {what.lower()} ({cost} a round for {rounds} rounds)</li>"
        for t, (what, cost, rounds) in LEGACY.items()) + "</ul>"
    if state.legacy_lines:
        out += "<h4>Still being paid</h4><ul>" + "".join(
            f"<li>{LEGACY[line['plant']][0]}: {LEGACY[line['plant']][1]} a round, {line['left']} round(s) left</li>"
            for line in state.legacy_lines) + "</ul>"
    return out


def _toggle_legacy(arg, value):
    runstate.state.legacy_on = not runstate.state.legacy_on


panel("legacy-panel", "deck-plants", "Legacy costs", legacy_body, actions={"legacy-toggle": _toggle_legacy},
      summary=lambda: f"Legacy costs ({len(runstate.state.legacy_lines)} running)" if runstate.state.legacy_lines else "Legacy costs")
