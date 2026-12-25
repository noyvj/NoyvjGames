"""Click handlers for the newer features (GC-27 challenges, then the market, R&D lab, storms ...), and the one function that
attaches their listeners. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document
from pyodide.ffi import create_proxy

import grid_runstate as runstate
from grid_autopilot import AUTOPILOT_CHOICES, AUTOPILOT_RESERVES, AUTOPILOT_RUN_ROUNDS
from grid_callouts import _confirm_dialog_ask
from grid_custom import custom_share_code, read_share_code
from grid_custom_ui import SLIDER_IDS, delete_saved, draft, load_library, save_draft_as, set_draft_value
from grid_campaign import CAMPAIGN_ORDER
from grid_campaign_ui import share_text
from grid_careerpanel import _copy_to_clipboard
from grid_rules import CHALLENGE_ORDER
from grid_replay_ui import copy_code, make_code, show_replay
from grid_compare import on_compare_click, render_compare
from grid_newplants_ui import apply_newplants_action, render_newplants
from grid_neighbours_ui import apply_neighbours_action, render_neighbours
from grid_dispatch_ui import apply_dispatch_action, render_dispatch
from grid_features_ui import apply_storm_prep_action
from grid_siting_ui import build_map
from grid_after_action import after_action
from grid_deck import build as build_deck
from grid_announce import _check_new_achievements_for_toast
from grid_runs import _start_new_run
from grid_renderer import render, wire_lazy_panels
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


def on_storm_prep_click(event=None):
    """FY-28: buy a storm preparation, or skip the step."""
    if apply_storm_prep_action(event):
        after_action()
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


def _make_custom_slider_handler(key):
    def handler(event=None):
        """C-9: move one builder slider (the draft only; nothing in the running game changes)."""
        set_draft_value(key, getattr(getattr(event, "target", None), "value", None))
        runstate.custom_message = ""
        render()
    return handler


def on_custom_weather(event=None):
    draft()["weather"] = 1 if getattr(getattr(event, "target", None), "checked", False) else 0
    render()


def on_custom_apply(event=None):
    if runstate.state.apply_custom_scenario(dict(draft())):
        runstate.custom_message = "Started from your custom scenario."
    else:
        runstate.custom_message = "A custom start can only be used before your first build, and not inside a campaign level."
    render()


def on_custom_save(event=None):
    runstate.custom_message = save_draft_as(document.getElementById("custom-name").value)
    render()


def on_custom_pick_saved(event=None):
    name = getattr(getattr(event, "target", None), "value", "")
    for entry in load_library():
        if entry["name"] == name:
            runstate.custom_draft = dict(entry["spec"])
            runstate.custom_selected = name
            runstate.custom_message = f"Loaded {name}. Press Start to use it."
            document.getElementById("custom-name").value = name
    render()


def on_custom_delete(event=None):
    runstate.custom_message = delete_saved(runstate.custom_selected)
    runstate.custom_selected = ""
    render()


def on_custom_copy(event=None):
    runstate.custom_message = "Code copied." if _copy_to_clipboard(custom_share_code(draft())) else "Your browser would not copy it: select the code and copy it by hand."
    render()


def on_custom_load_code(event=None):
    spec, reason = read_share_code(document.getElementById("custom-code").value)
    if spec is None:
        runstate.custom_message = reason
    else:
        runstate.custom_draft = spec
        runstate.custom_message = "Code read. Press Start to use it."
    render()


def on_replay_make(event=None):
    """C-29: write a replay code for the run being played into the field."""
    code, reason = make_code()
    document.getElementById("replay-code").value = code or ""
    runstate.replay_message = "Code made. Copy it to share this run." if code else reason
    render()


def on_replay_copy(event=None):
    runstate.replay_message = copy_code(document.getElementById("replay-code").value)
    render()


def on_replay_watch(event=None):
    show_replay(document.getElementById("replay-code").value)
    render()


def on_replay_scrub(event=None):
    render()


def on_newplants_click(event=None):
    """GC-5: build or retire a new-technology plant."""
    if apply_newplants_action(event):
        after_action()
        render()
        _check_new_achievements_for_toast()


def on_neighbours_click(event=None):
    """FY-27: turn neighbour trading on or off, or accept this round's offer."""
    if apply_neighbours_action(event):
        after_action()
        render()


def on_dispatch_click(event=None):
    """GC-3: the daily dispatch puzzle's buttons."""
    if apply_dispatch_action(event):
        after_action()
        render()


def on_toggle_map(event=None):
    """GC-7: the siting map, before the first build only."""
    if runstate.state.set_map(not runstate.state.map_on):
        render()


def _make_map_tile_handler(tile):
    def handler(event=None):
        if runstate.state.map_select(tile):
            render()
    return handler


def on_buy_line(event=None):
    if runstate.state.buy_line(runstate.state.map_selected):
        render()


def on_deck_change(changed):
    """After a button in one of the deck panels: bank what changed, redraw, announce any unlock."""
    if changed:
        after_action()
    render()
    if changed:
        _check_new_achievements_for_toast()


def wire_extras_listeners():
    """Called once from setup() in game.py."""
    build_deck(on_deck_change)
    build_map(on_toggle_map, _make_map_tile_handler, on_buy_line)
    document.getElementById("challenge-cycle-button").addEventListener("click", create_proxy(on_cycle_challenge))
    document.getElementById("storm-toggle-button").addEventListener("click", create_proxy(on_toggle_storm_season))
    document.getElementById("storm-insulate-button").addEventListener("click", create_proxy(on_insulate_for_storm))
    document.getElementById("storm-prep").addEventListener("click", create_proxy(on_storm_prep_click))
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
    for key, element_id in SLIDER_IDS.items():
        document.getElementById(element_id).addEventListener("input", create_proxy(_make_custom_slider_handler(key)))
    document.getElementById("custom-weather").addEventListener("change", create_proxy(on_custom_weather))
    document.getElementById("custom-apply-button").addEventListener("click", create_proxy(on_custom_apply))
    document.getElementById("custom-save-button").addEventListener("click", create_proxy(on_custom_save))
    document.getElementById("custom-saved").addEventListener("change", create_proxy(on_custom_pick_saved))
    document.getElementById("custom-delete-button").addEventListener("click", create_proxy(on_custom_delete))
    document.getElementById("custom-copy-button").addEventListener("click", create_proxy(on_custom_copy))
    document.getElementById("custom-load-button").addEventListener("click", create_proxy(on_custom_load_code))
    document.getElementById("replay-make-button").addEventListener("click", create_proxy(on_replay_make))
    document.getElementById("replay-copy-button").addEventListener("click", create_proxy(on_replay_copy))
    document.getElementById("replay-watch-button").addEventListener("click", create_proxy(on_replay_watch))
    document.getElementById("replay-slider").addEventListener("input", create_proxy(on_replay_scrub))
    wire_lazy_panels()
    document.getElementById("compare-body").addEventListener("click", create_proxy(on_compare_click))
    document.getElementById("compare-panel").addEventListener("toggle", create_proxy(lambda event=None: render_compare()))
    document.getElementById("newplants-body").addEventListener("click", create_proxy(on_newplants_click))
    document.getElementById("newplants-panel").addEventListener("toggle", create_proxy(lambda event=None: render_newplants()))
    document.getElementById("neighbours-body").addEventListener("click", create_proxy(on_neighbours_click))
    document.getElementById("neighbours-panel").addEventListener("toggle", create_proxy(lambda event=None: render_neighbours()))
    document.getElementById("dispatch-body").addEventListener("click", create_proxy(on_dispatch_click))
    document.getElementById("dispatch-panel").addEventListener("toggle", create_proxy(lambda event=None: render_dispatch()))
    document.getElementById("town-retrain-button").addEventListener("click", create_proxy(on_fund_retraining))
    document.getElementById("town-phased-button").addEventListener("click", create_proxy(on_toggle_town_phased))
