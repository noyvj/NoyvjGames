"""Click handlers for the newer features (GC-27 challenges, then the market, R&D lab, storms ...), and the one function that
attaches their listeners. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document
from pyodide.ffi import create_proxy

import grid_runstate as runstate
from grid_autopilot import AUTOPILOT_CHOICES, AUTOPILOT_RESERVES, AUTOPILOT_RUN_ROUNDS
from grid_callouts import _confirm_dialog_ask
from grid_campaign import CAMPAIGN_ORDER
from grid_campaign_ui import share_text
from grid_careerpanel import _copy_to_clipboard
from grid_rules import CHALLENGE_ORDER
from grid_runs import _start_new_run
from grid_renderer import render
from grid_handlers_play import on_auto_advance


def on_cycle_challenge(event=None):
    """GC-27: cycle none -> Net-Zero Sprint -> Coal Forever -> Frugal -> Nuclear Renaissance -> none (before the first build)."""
    options = [""] + list(CHALLENGE_ORDER)
    nxt = options[(options.index(runstate.state.challenge) + 1) % len(options)]
    runstate.state.set_challenge(nxt)
    render()


def on_fund_retraining(event=None):
    """GC-14: spend funds to raise the town's support (and end a protest)."""
    runstate.state.fund_retraining()
    render()


def on_toggle_town_phased(event=None):
    runstate.state.toggle_town_phased()
    render()


def on_toggle_storm_season(event=None):
    """GC-24: switch the opt-in storm season on or off."""
    runstate.state.toggle_storm_season()
    render()


def on_insulate_for_storm(event=None):
    runstate.state.insulate_for_storm()
    render()


def _make_rnd_handler(plant_type):
    def handler(event=None):
        """GC-20: one research try on this plant type."""
        runstate.state.invest_rnd(plant_type)
        render()
    return handler


def on_toggle_market(event=None):
    """GC-18: switch the opt-in energy market on or off."""
    runstate.state.toggle_market()
    render()


def on_sign_contract(event=None):
    runstate.state.sign_contract()
    render()


def _make_autopilot_plant_handler(slot):
    def handler(event=None):
        """GC-16: cycle rule `slot` through the plants the manager can build (the smart manager adds cheapest renewable)."""
        state = runstate.state
        smart = "autopilot_smart" in state.perks
        choices = [c for c in AUTOPILOT_CHOICES if smart or c != "cheapest_renewable"]
        rule = state.autopilot_rules[slot] if slot < len(state.autopilot_rules) else None
        nxt = choices[0] if rule is None else choices[(choices.index(rule["plant"]) + 1) % len(choices)] if rule["plant"] in choices else choices[0]
        state.set_autopilot_rule(slot, nxt, rule["reserve"] if rule else 0)
        render()
    return handler


def _make_autopilot_reserve_handler(slot):
    def handler(event=None):
        state = runstate.state
        if slot >= len(state.autopilot_rules):
            return
        rule = state.autopilot_rules[slot]
        nxt = AUTOPILOT_RESERVES[(AUTOPILOT_RESERVES.index(rule["reserve"]) + 1) % len(AUTOPILOT_RESERVES)]
        state.set_autopilot_rule(slot, rule["plant"], nxt)
        render()
    return handler


def on_autopilot_run(event=None):
    """GC-16: run the manager's rules before each of up to five rounds, stopping at the first thing needing a decision."""
    on_auto_advance(None, before_round=runstate.state.autopilot_step, max_rounds=AUTOPILOT_RUN_ROUNDS)


def on_cycle_campaign_level(event=None):
    """GC-12: step none -> level 1 ... level 12 -> none (only before the first build; the level sets its own start)."""
    options = [""] + list(CAMPAIGN_ORDER)
    nxt = options[(options.index(runstate.state.campaign_level) + 1) % len(options)]
    runstate.state.start_campaign_level(nxt)
    render()


def on_leave_campaign(event=None):
    """GC-12: drop the level and start a fresh ordinary run (asks first: the level's progress is not kept)."""
    def do_leave():
        _start_new_run()
        render()

    _confirm_dialog_ask(
        action_id="grid-leave-campaign",
        message="Leave this campaign level? Your grid resets to a fresh ordinary start. Stars you already won are kept.",
        confirm_label="Leave the level",
        on_confirm=do_leave,
    )


def on_copy_campaign_result(event=None):
    text = share_text()
    if text:
        _copy_to_clipboard(text)


def wire_extras_listeners():
    """Called once from setup() in game.py."""
    document.getElementById("challenge-cycle-button").addEventListener("click", create_proxy(on_cycle_challenge))
    document.getElementById("storm-toggle-button").addEventListener("click", create_proxy(on_toggle_storm_season))
    document.getElementById("storm-insulate-button").addEventListener("click", create_proxy(on_insulate_for_storm))
    for plant_type in ("solar", "wind", "hydro"):
        document.getElementById(f"rnd-{plant_type}-button").addEventListener("click", create_proxy(_make_rnd_handler(plant_type)))
    document.getElementById("market-toggle-button").addEventListener("click", create_proxy(on_toggle_market))
    document.getElementById("market-contract-button").addEventListener("click", create_proxy(on_sign_contract))
    for slot in range(3):
        document.getElementById(f"autopilot-rule-{slot + 1}-plant").addEventListener("click", create_proxy(_make_autopilot_plant_handler(slot)))
        document.getElementById(f"autopilot-rule-{slot + 1}-reserve").addEventListener("click", create_proxy(_make_autopilot_reserve_handler(slot)))
    document.getElementById("autopilot-run-button").addEventListener("click", create_proxy(on_autopilot_run))
    document.getElementById("campaign-level-button").addEventListener("click", create_proxy(on_cycle_campaign_level))
    document.getElementById("campaign-leave-button").addEventListener("click", create_proxy(on_leave_campaign))
    document.getElementById("campaign-copy-button").addEventListener("click", create_proxy(on_copy_campaign_result))
    document.getElementById("town-retrain-button").addEventListener("click", create_proxy(on_fund_retraining))
    document.getElementById("town-phased-button").addEventListener("click", create_proxy(on_toggle_town_phased))
