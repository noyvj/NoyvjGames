"""Page text for the newer features that have a GridState mixin (town support, then storms, the R&D lab, the market ...).
Kept apart from those modules because GridState itself must not need the page (`js`): tests and the shadow grid build
a GridState with no page at all. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_rules import PLANT_LABEL
from grid_autopilot import AUTOPILOT_MAX_RULES, AUTOPILOT_RUN_ROUNDS
from grid_market import CONTRACT_ROUNDS
from grid_rnd import LAB_PERKS, RND_MAX_LEVEL, RND_TYPES
from grid_storm import STORM_NOTICE_ROUNDS, STORM_PREP, STORM_TRACKS
from grid_town import TOWN_PHASED_FEE, TOWN_RETRAIN_GAIN, town_text
from grid_ui import action_of, button, set_html


def render_town():
    state = runstate.state
    document.getElementById("town-text").innerText = town_text(state)
    document.getElementById("town-summary").innerText = (
        f"Town support: {state.town_support}/100 ({state.town_word()})" if state.town_started else "Town support"
    )
    meter = document.getElementById("town-meter")
    meter.value = state.town_support
    meter.hidden = not state.town_started
    retrain = document.getElementById("town-retrain-button")
    retrain.innerText = f"Fund retraining ({state.town_retrain_cost():.0f}): +{TOWN_RETRAIN_GAIN} support"
    retrain.disabled = not state.can_fund_retraining()
    retrain.title = "Needs the town to have been tested, support below 100 and enough funds."
    phased = document.getElementById("town-phased-button")
    phased.innerText = f"Phased closures: {'ON' if state.town_phased else 'OFF'}"
    phased.title = (
        f"On: each coal or gas plant you retire costs {TOWN_PHASED_FEE} more and halves the support hit."
    )


def storm_text(state):
    if not state.storm_enabled:
        return (
            "Storm season is off. Switch it on and a named storm is forecast three rounds ahead: which plants are in its "
            "path and how many units it could hit. You can insulate, service plants and keep batteries to ride it out. "
            "A storm only cuts one round's output and costs a repair bill; no plant is ever destroyed."
        )
    storm = state.storm_ahead()
    if storm is None:
        text = f"Storm season is on. No storm is forecast within {STORM_NOTICE_ROUNDS} rounds."
    else:
        track = STORM_TRACKS[storm["track"]]
        path = " and ".join(PLANT_LABEL[t] for t in track["types"])
        when = "this round" if storm["ahead"] == 0 else f"in {storm['ahead']} round(s), round {storm['round']}"
        hits = state.storm_hits(storm)
        hit_text = ", ".join(f"{n} {PLANT_LABEL[t]}" for t, n in hits.items()) or "no plants"
        text = (
            f"Storm {storm['name']}, {track['label']}, lands {when}. In its path: {path}. Damage radius: up to "
            f"{storm['radius']} unit(s) of each. Expected to hit: {hit_text}."
        )
        if state.storm_insulated_for == storm["round"]:
            text += " The grid is insulated for it."
        else:
            text += f" Insulating costs {state.storm_insulate_cost(storm):.0f} and halves the hits; servicing (Maintain) the plants in its path trims them too."
    if state.last_storm_message:
        text += " " + state.last_storm_message
    return text


def storm_prep_html(state):
    """FY-28: the preparation step's buttons, or nothing while no storm is close."""
    storm = state.prep_open()
    if storm is None:
        return ""
    bought = state.prep_items(storm)
    buttons = [
        button(
            f"prep-{key}", f"{label}: bought" if key in bought else f"{label} ({cost}): {effect}",
            key in bought or state.funds < cost,
        )
        for key, (cost, label, effect) in STORM_PREP.items()
    ]
    if state.prep_pending():
        buttons.append(button("prep-skip", "Skip preparation"))
    return (
        f'<p class="comparison-message">Get ready for Storm {storm["name"]}: buy any of these, or skip.</p>'
        f'<div class="panel-buttons">{"".join(buttons)}</div>'
    )


def apply_storm_prep_action(event):
    """Buy one preparation or skip the step, from a delegated click. Returns True when something changed."""
    action = action_of(event) or ""
    verb, _, item = action.partition("-")
    if verb != "prep":
        return False
    return runstate.state.skip_prep() if item == "skip" else runstate.state.buy_prep(item)


def render_storm():
    state = runstate.state
    document.getElementById("storm-text").innerText = storm_text(state)
    forecast = " (prepare now)" if state.prep_pending() else " (storm forecast)" if state.storm_ahead() else ""
    document.getElementById("storm-summary").innerText = "Storm season: ON" + forecast if state.storm_enabled else "Storm season"
    set_html("storm-prep", storm_prep_html(state))
    toggle = document.getElementById("storm-toggle-button")
    toggle.innerText = f"Storm season: {'ON' if state.storm_enabled else 'OFF'}"
    insulate = document.getElementById("storm-insulate-button")
    cost = state.storm_insulate_cost()
    insulate.innerText = f"Insulate the grid ({cost:.0f})" if cost else "Insulate the grid"
    insulate.disabled = not state.can_insulate()
    insulate.title = "Available once a storm is forecast and you can afford it."


def rnd_text(state):
    parts = []
    for plant_type in RND_TYPES:
        level = state.rnd_levels[plant_type]
        label = PLANT_LABEL[plant_type]
        if level >= RND_MAX_LEVEL:
            parts.append(f"{label}: fully researched (level {level} of {RND_MAX_LEVEL}).")
            continue
        guarantee = state.rnd_tries_to_guarantee(plant_type)
        sure = "the next try is certain" if guarantee == 0 else f"certain after {guarantee} more dead end(s) in a row"
        parts.append(
            f"{label}: level {level} of {RND_MAX_LEVEL}, a try costs {state.rnd_cost(plant_type):.0f}, odds "
            f"{state.rnd_odds(plant_type) * 100:.0f}% ({sure})."
        )
    text = " ".join(parts)
    owned = " then ".join(f"{name} ({'owned' if perk in state.perks else 'not yet'})" for perk, name in LAB_PERKS)
    text += f" Lab upgrades, in the Career upgrade tree's R&D lab branch: {owned}."
    if state.rnd_message:
        text += " " + state.rnd_message
    return text


def render_rnd():
    state = runstate.state
    document.getElementById("rnd-text").innerText = rnd_text(state)
    total = sum(state.rnd_levels.values())
    document.getElementById("rnd-summary").innerText = f"R&D lab: {total} breakthrough(s)" if total else "R&D lab"
    for plant_type in RND_TYPES:
        button = document.getElementById(f"rnd-{plant_type}-button")
        full = state.rnd_levels[plant_type] >= RND_MAX_LEVEL
        button.innerText = (
            f"{PLANT_LABEL[plant_type]}: done" if full
            else f"Research {PLANT_LABEL[plant_type]} ({state.rnd_cost(plant_type):.0f}, {state.rnd_odds(plant_type) * 100:.0f}%)"
        )
        button.disabled = not state.can_invest_rnd(plant_type)
        button.title = (
            "Proven methods: every try is a breakthrough." if "lab_methods" in state.perks
            else f"A dead end refunds {state.rnd_refund_fraction() * 100:.0f}% of the spend and raises the next try's odds."
        )


def market_text(state):
    if not state.market_enabled:
        return (
            "The energy market is off: every unit of demand you meet earns the usual price. Switch it on and the price "
            "becomes a spot multiplier that drifts each round. You can lock it with a four-round contract (a 10% bonus "
            "whenever you meet all of the demand) or ride the spot price."
        )
    text = f"Spot price: x{state.market_price:.2f}."
    if state.market_history:
        text += " Recent rounds: " + ", ".join(f"x{p:.2f}" for p in state.market_history[-5:]) + "."
    contract = state.market_contract
    if contract:
        text += (
            f" Contract: locked at x{contract['price']:.2f} for {contract['left']} more round(s), +10% when all demand is met."
        )
    else:
        text += " No contract: you earn the spot price."
    if state.market_contract_earned or state.market_contract_cost:
        net = state.market_contract_earned - state.market_contract_cost
        word = "earned" if net >= 0 else "cost"
        text += f" Contracts so far have {word} {abs(net):.0f} compared with riding the spot price."
    return text


def render_market():
    state = runstate.state
    document.getElementById("market-text").innerText = market_text(state)
    document.getElementById("market-summary").innerText = (
        f"Energy market: spot x{state.market_price:.2f}" + (" (contract)" if state.market_contract else "")
        if state.market_enabled else "Energy market"
    )
    toggle = document.getElementById("market-toggle-button")
    toggle.innerText = f"Energy market: {'ON' if state.market_enabled else 'OFF'}"
    contract = document.getElementById("market-contract-button")
    contract.innerText = f"Sign a {CONTRACT_ROUNDS}-round contract at x{state.market_price:.2f}"
    contract.disabled = not state.can_sign_contract()
    contract.title = "Needs the market on and no contract running. Locks today's price and adds a 10% delivery bonus."


AUTOPILOT_CHOICE_LABEL = {"cheapest_renewable": "cheapest renewable", **{t: PLANT_LABEL[t].lower() for t in PLANT_LABEL}}


def autopilot_text(state):
    slots = state.autopilot_slots()
    if slots == 0:
        return (
            "No manager hired yet. Buy the Autopilot manager in the Career panel's Automation branch (career points) and it "
            "will build for you from a priority list you set, up to five rounds at a time."
        )
    if not state.autopilot_rules:
        return f"Your manager follows up to {slots} rules, top one first. Set a rule: pick what to build and how many funds to keep back."
    lines = []
    for i, rule in enumerate(state.autopilot_rules[:slots], 1):
        lines.append(f"{i}. Build {AUTOPILOT_CHOICE_LABEL[rule['plant']]} while funds stay above {rule['reserve']}.")
    smart = "builds only what next round's demand needs" if "autopilot_smart" in state.perks else "builds one unit per rule each round"
    return " ".join(lines) + f" The manager {smart}, and stops at the first disruption, breakdown or offer."


def render_autopilot():
    state = runstate.state
    slots = state.autopilot_slots()
    document.getElementById("autopilot-text").innerText = autopilot_text(state)
    document.getElementById("autopilot-summary").innerText = (
        f"Autopilot: {len(state.autopilot_rules[:slots])} rule(s)" if slots and state.autopilot_rules else "Autopilot"
    )
    for i in range(AUTOPILOT_MAX_RULES):
        plant_button = document.getElementById(f"autopilot-rule-{i + 1}-plant")
        reserve_button = document.getElementById(f"autopilot-rule-{i + 1}-reserve")
        unlocked = i < slots
        plant_button.hidden = reserve_button.hidden = not unlocked
        rule = state.autopilot_rules[i] if i < len(state.autopilot_rules) else None
        plant_button.innerText = f"Rule {i + 1}: " + (f"build {AUTOPILOT_CHOICE_LABEL[rule['plant']]}" if rule else "(empty)")
        reserve_button.innerText = f"keep {rule['reserve']} back" if rule else "keep 0 back"
        reserve_button.disabled = rule is None
    run = document.getElementById("autopilot-run-button")
    run.innerText = f"Run autopilot up to {AUTOPILOT_RUN_ROUNDS} rounds"
    blocked = state.policy_lever_available or state.grant_offer is not None
    run.disabled = slots == 0 or not state.autopilot_rules or blocked
    run.title = "Needs a manager, at least one rule, and no open policy or grant offer."
