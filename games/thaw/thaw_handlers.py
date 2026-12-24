"""Click handlers: every on_* function that changes the game, plus the factories that build them."""

import json

import info_page
from js import document

import thaw_runstate as runstate
from thaw_scientist import set_scientist_view
from thaw_achievements import (
    _check_new_achievements_for_toast, render_skins, set_skin, update_achievements_display,
)
from thaw_events import resolve_crises, resolve_grants, take_announcements
from thaw_bridge import _read_local_storage_item, _write_local_storage_item
from thaw_challenge import challenge_status_text, check_challenge_end, start_challenge, start_problem
from thaw_rules import CHALLENGE_BY_KEY
from thaw_stabilise import move_cursor, offer_puzzles
from thaw_director import after_round as director_after_round, before_round as director_before_round, directing, enter as director_enter, is_active as sandbox_is_active, leave as director_leave
from thaw_share import (
    after_friend_round, checkpoints, friend, make_code, message as share_message, note_checkpoint, read_code,
    selected_round, take_over,
)
from thaw_flavour import start_temperature_roll
from thaw_loading import load_state
from thaw_mechanics import (
    apply_tipping_cascades, bank_carbon_credits, deliver_crate_if_due, lock_forecast, open_crate,
    resolve_forecast, set_long_game, spend_carbon_credits,
)
from thaw_model import SECONDARY_REGIONS, deg, escalation_level, region, region_b, region_c, set_hold_the_line
from thaw_panels import (
    render_climate_scientist, render_info_page, update_changelog_display, update_community_compare_panel,
)
from thaw_presets import (
    _guard_spend, _preset_weights, _preset_spend, apply_custom_preset, apply_preset, custom_preset_weights,
    render_confirm_threshold, save_custom_preset, set_confirm_threshold, set_hard_mode,
)
from thaw_readouts import (
    _routing_selection, apply_balance_bonus, highlights_text, render_rate_inspector, round_announcement,
    route_funds, set_temp_unit,
)
from thaw_records import render_climate_archive
from thaw_renderer import render
from thaw_rules import CATEGORIES, RESCUE_COST
from thaw_runs import _announce_escalation, check_run_end, render_compare
from thaw_saveparts import load_problems, render_load_notice
from thaw_savestate import get_state, live_state
from thaw_setup import handle_setup_action
from thaw_sciencelog import (
    MAX_PINNED, _auto_play_worst_case_region, _log_action, _record_round_events, render_science_log,
    science_log, science_log_text, set_log_filter, set_log_pinned, set_log_query, set_log_read,
)
from thaw_settingscode import export_settings_code, import_settings_code, settings_code_message
from thaw_station import station_owns
from thaw_timeline import UNDO_COST, can_undo, render_planner, render_replay, replay_rounds, replay_selected
from thaw_views import _focus_key, _focus_region_for, render_board, render_focus, set_board_sort


def on_log_filter(name):
    def handler(event=None):
        if set_log_filter(name):
            render_science_log()
    return handler


def on_log_search(event=None):
    set_log_query(document.getElementById("log-search").value)
    render_science_log()


def on_log_list_click(event=None):
    """One delegated listener for every pin button in the list (the buttons are re-created on each
    render, so they cannot carry their own listeners)."""
    target = getattr(event, "target", None)
    closest = getattr(target, "closest", None)
    button = closest("button[data-pin-index]") if closest is not None else None
    if button is None or button.getAttribute("data-pin-index") is None:
        read_button = closest("button[data-read-index]") if closest is not None else None
        if read_button is not None:
            _toggle_log_read(read_button)
        return
    try:
        index = int(button.getAttribute("data-pin-index"))
    except (TypeError, ValueError, AttributeError):
        return
    entry = science_log[index] if 0 <= index < len(science_log) else None
    if entry is None:
        return
    if set_log_pinned(index, not entry.get("pinned")):
        render()
    else:
        document.getElementById("log-status").innerText = (
            f"You can pin up to {MAX_PINNED} entries; unpin one first." if not entry.get("pinned") else ""
        )


def _toggle_log_read(button):
    try:
        index = int(button.getAttribute("data-read-index"))
    except (TypeError, ValueError, AttributeError):
        return
    if 0 <= index < len(science_log) and set_log_read(index, not science_log[index].get("read")):
        render_science_log()


def on_copy_log(event=None):
    status = document.getElementById("log-status")
    text = science_log_text()
    if not text:
        status.innerText = "The log is empty."
        return
    try:
        from js import navigator  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        navigator.clipboard.writeText("Thaw scientist's log\n" + text)
        status.innerText = "Log copied to the clipboard as plain text."
    except Exception:  # noqa: BLE001 -- no clipboard (tests, or a blocked page)
        status.innerText = "Copy isn't available here: select the entries above instead."


def _make_custom_preset_handler(prefix):
    def handler(event=None):
        if _guard_spend(
            _preset_spend(SECONDARY_REGIONS[prefix], custom_preset_weights()),
            f"Spend {{amount}} funds on the Custom mix in Region {prefix.upper()}?",
            "thaw-custom-preset",
            lambda: _finish_custom_preset(prefix),
        ):
            return
        _finish_custom_preset(prefix)
    return handler


def _finish_custom_preset(prefix):
    apply_custom_preset(SECONDARY_REGIONS[prefix])
    render()
    _check_new_achievements_for_toast()


def _make_save_preset_handler(prefix):
    def handler(event=None):
        save_custom_preset(SECONDARY_REGIONS[prefix])
        render()
    return handler


def on_confirm_threshold_change(event=None):
    set_confirm_threshold(document.getElementById("confirm-threshold-select").value)
    render_confirm_threshold()


def on_run_setup_click(event=None):
    """One delegated listener for every button in the Run setup panel and the station desk (their buttons are
    rebuilt when the game changes, so they cannot carry their own listeners)."""
    target = getattr(event, "target", None)
    closest = getattr(target, "closest", None)
    button = closest("[data-action]") if closest is not None else None
    if button is None:
        return
    action = button.getAttribute("data-action")
    if handle_setup_action(action):
        render()
        _check_new_achievements_for_toast()
        _refocus_action(action)


def on_ladder_start(level_id):
    """The level screen's Play button: starts the rung (or says why it cannot), then redraws."""
    if start_challenge(level_id):
        document.getElementById("sr-announcer").innerText = (
            f"Ladder challenge started: {CHALLENGE_BY_KEY[level_id]['title']}. {challenge_status_text()}"
        )
        render()
    else:
        document.getElementById("sr-announcer").innerText = start_problem() or "That ladder challenge could not start."


def on_desk_keydown(event=None):
    """GG-10: arrow keys, Home and End move the one tab stop around the sensor map (only while a cell has focus)."""
    target = getattr(event, "target", None)
    closest = getattr(target, "closest", None)
    if closest is None or closest(".sensor-cell") is None:
        return
    cell = move_cursor(getattr(event, "key", ""))
    if cell is None:
        return
    event.preventDefault()
    render()
    try:
        document.querySelector(f'[data-stab-cell="{cell}"], [data-action="stab-cell:{cell}"]').focus()
    except Exception:  # noqa: BLE001 -- no focus support (tests)
        pass


def _refocus_action(action):
    """A rebuilt button loses keyboard focus, so it goes back to the same action (or the desk when it is gone)."""
    try:
        again = document.querySelector(f'[data-action="{action}"]') or document.getElementById("station-desk")
        again.focus()
    except Exception:  # noqa: BLE001 -- no focus support (tests)
        pass


def on_toggle_hard_mode(event=None):
    set_hard_mode(not runstate.hard_mode)
    render()


def on_toggle_info_page(event=None):
    runstate.info_page_open = info_page.toggle(runstate.info_page_open)
    render_info_page()


def _make_carbon_handler(key):
    def handler(event=None):
        if spend_carbon_credits(key):
            render()
    return handler


def on_open_crate(event=None):
    result = open_crate()
    if result is None:
        return
    document.getElementById("sr-announcer").innerText = f"Supply crate opened. {result[1]}"
    render()
    _check_new_achievements_for_toast()


def on_toggle_framing(event=None):
    runstate.framing = "global" if runstate.framing == "regional" else "regional"
    render()


def on_toggle_long_game(event=None):
    set_long_game(not runstate.long_game)
    render()


def on_lock_forecast(event=None):
    """The box is read in the unit chosen in Settings, then stored in the game's own degrees."""
    raw = document.getElementById("forecast-input").value
    try:
        raw = str(float(str(raw).strip()) / (1.8 if runstate.temp_unit == "f" else 1.0))
    except (TypeError, ValueError):
        pass  # lock_forecast() rejects it
    if lock_forecast(raw):
        render()


def on_toggle_achievements(event=None):
    runstate.achievements_open = not runstate.achievements_open
    update_achievements_display()


def on_skin_change(event=None):
    chosen = document.getElementById("skin-select").value
    set_skin(chosen)
    render_skins()


def on_toggle_archive(event=None):
    runstate.archive_open = not runstate.archive_open
    render_climate_archive()


def on_toggle_changelog(event=None):
    runstate.changelog_open = not runstate.changelog_open
    update_changelog_display()


def on_toggle_community_compare(event=None):
    runstate.community_compare_open = not runstate.community_compare_open
    update_community_compare_panel()


def on_toggle_climate_scientist(event=None):
    runstate.climate_scientist_open = not runstate.climate_scientist_open
    render_climate_scientist()


def on_climate_scientist_click(event=None):
    """G-9: the panel is rebuilt on every redraw, so its scientist-view toggle is heard on the panel itself."""
    closest = getattr(getattr(event, "target", None), "closest", None)
    if closest is None or closest('[data-action="scientist-view"]') is None:
        return
    set_scientist_view(not runstate.scientist_view)
    render()


def on_routing_change(event=None):
    render()


def on_send_convoy(event=None):
    src, dst = _routing_selection()
    if route_funds(src, dst):
        render()


def on_rate_inspector_region_change(event=None):
    render_rate_inspector()


def on_copy_highlights(event=None):
    status = document.getElementById("highlights-status")
    try:
        from js import navigator  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        navigator.clipboard.writeText(highlights_text())
        status.innerText = "Copied to the clipboard."
    except Exception:  # noqa: BLE001 -- no clipboard (tests, or a blocked page)
        status.innerText = "Copy isn't available here: select the three lines above instead."


def on_temp_unit_change(event=None):
    if set_temp_unit(document.getElementById("temp-unit-select").value):
        render()


def on_compare_change(event=None):
    render_compare()


def on_toggle_hold_the_line(event=None):
    set_hold_the_line(not runstate.hold_the_line)
    render()


def _make_board_sort_handler(key):
    def handler(event=None):
        if set_board_sort(key):
            render_board()
    return handler


def on_focus_region_change(event=None):
    render_focus()


def _make_focus_invest_handler(category):
    def handler(event=None):
        if runstate.run_over:
            return
        _focus_region_for(_focus_key()).invest(category)
        render()
        _check_new_achievements_for_toast()
    return handler


def _do_focus_rescue(key):
    r = _focus_region_for(key)
    if r.rescue():
        _log_action(key.upper(), "the one-time emergency rescue was used.")
        render()
        _check_new_achievements_for_toast()


def on_focus_rescue(event=None):
    key = _focus_key()
    if _focus_region_for(key).can_rescue() and _guard_spend(
        RESCUE_COST, f"Use Region {key.upper()}'s one emergency rescue for {{amount}} funds?",
        "thaw-rescue", lambda: _do_focus_rescue(key),
    ):
        return
    _do_focus_rescue(key)


def on_planner_change(event=None):
    render_planner()


def on_planner_reset(event=None):
    for category in CATEGORIES:
        document.getElementById(f"planner-{category}").value = ""
    document.getElementById("planner-repeat").checked = False
    render_planner()


def undo_last_round():
    """Restores the pre-Advance snapshot and charges the cost. Returns True if it happened."""
    if not can_undo():
        return False
    snapshot = json.loads(json.dumps(runstate._undo_snapshot))
    # interface choices that are not part of the round stay as the player has them now
    keep_info, keep_d, keep_d_intro = runstate.info_page_open, runstate.worst_case_region_revealed, runstate.worst_case_intro_seen
    keep_labels = (region_b.strategy_label, region_c.strategy_label)
    remembered = list(checkpoints)
    load_state(snapshot)
    checkpoints[:] = [c for c in remembered if c["round"] < region.round_number]
    runstate.info_page_open, runstate.worst_case_region_revealed, runstate.worst_case_intro_seen = keep_info, keep_d, keep_d_intro
    region_b.strategy_label, region_c.strategy_label = keep_labels
    document.getElementById("b-strategy-label-input").value = region_b.strategy_label
    document.getElementById("c-strategy-label-input").value = region_c.strategy_label
    region.funds -= UNDO_COST
    runstate.undo_used = True
    runstate._undo_snapshot = None
    document.getElementById("sr-announcer").innerText = f"Rewound to round {region.round_number}."
    render()
    return True


def on_undo(event=None):
    undo_last_round()


def on_replay_change(event=None):
    runstate.replay_follow = replay_selected() >= replay_rounds()
    render_replay()


def on_replay_step(delta):
    def handler(event=None):
        n = replay_rounds()
        if n < 1:
            return
        target = replay_selected() + delta if delta not in ("first", "last") else (1 if delta == "first" else n)
        document.getElementById("replay-slider").value = str(max(1, min(n, target)))
        runstate.replay_follow = replay_selected() >= n
        render_replay()
    return handler


def on_dismiss_load_notice(event=None):
    del load_problems[:]
    render_load_notice()


def _make_invest_handler(category):
    def handler(event=None):
        region.invest(category)
        render()
        _check_new_achievements_for_toast()
    return handler


def _make_secondary_invest_handler(prefix, category):
    def handler(event=None):
        SECONDARY_REGIONS[prefix].invest(category)
        render()
        _check_new_achievements_for_toast()
    return handler


def _make_policy_stance_handler(key):
    def handler(event=None):
        if region.choose_policy_stance(key):
            render()
            _check_new_achievements_for_toast()
    return handler


def _do_rescue(prefix):
    target = region if prefix == "" else SECONDARY_REGIONS[prefix]
    if target.rescue():
        _log_action((prefix or "a").upper(), "the one-time emergency rescue was used.")
        render()
        _check_new_achievements_for_toast()


def _make_rescue_handler(prefix):
    """G21: prefix "" is Region A, "b"/"c" the secondary regions."""
    def handler(event=None):
        target = region if prefix == "" else SECONDARY_REGIONS[prefix]
        # G-23: the rescue is the biggest single spend, so it can ask first (only when it would go through).
        if target.can_rescue() and _guard_spend(
            RESCUE_COST, f"Use Region {(prefix or 'a').upper()}'s one emergency rescue for {{amount}} funds?",
            "thaw-rescue", lambda: _do_rescue(prefix),
        ):
            return
        _do_rescue(prefix)
    return handler


def apply_station_preset(prefix):
    """GG-3: the fourth preset button (station.js), with the same spend confirmation as the other three."""
    if str(prefix) in SECONDARY_REGIONS and station_owns("steady-preset"):
        _make_preset_handler(str(prefix), "steady")()


def _make_preset_handler(prefix, preset_name):
    def handler(event=None):
        r = SECONDARY_REGIONS[prefix]
        if _guard_spend(
            _preset_spend(r, _preset_weights(preset_name)),
            f"Spend {{amount}} funds on the {preset_name} preset in Region {prefix.upper()}?",
            "thaw-preset", lambda: _finish_preset(prefix, preset_name),
        ):
            return
        _finish_preset(prefix, preset_name)
    return handler


def _finish_preset(prefix, preset_name):
    apply_preset(SECONDARY_REGIONS[prefix], preset_name)
    render()
    _check_new_achievements_for_toast()


def _make_strategy_label_handler(prefix):
    """G4: reads the input's current value straight off the DOM into
    state on every "input" event. Deliberately does NOT call render() —
    render() never writes this input's .value back (see setup()'s own
    comment), but avoiding the call entirely also sidesteps ever needing
    to reason about it, and there's nothing else on screen this label
    needs to update."""
    def handler(event=None):
        SECONDARY_REGIONS[prefix].strategy_label = document.getElementById(
            f"{prefix}-strategy-label-input"
        ).value
    return handler


def on_toggle_worst_case_region(event=None):
    if runstate.worst_case_region_revealed:
        runstate.worst_case_intro_seen = True  # closing it after the first look retires the note
    runstate.worst_case_region_revealed = not runstate.worst_case_region_revealed
    render()
    _check_new_achievements_for_toast()


def on_advance_round(event=None):
    if runstate.run_over:
        return
    # GG-17: remember exactly how things stand before this round (one rewind per run uses it).
    if sandbox_is_active():  # GG-8: the stewards act first; there is no rewind in the sandbox
        if directing():
            director_before_round()
    else:
        runstate._undo_snapshot = json.loads(json.dumps(get_state()))
    level_before = escalation_level(region.round_number)
    temperature_before = region.temperature
    region.advance_round()
    resolve_forecast()
    for r in SECONDARY_REGIONS.values():
        r.advance_round()
    apply_tipping_cascades()
    bank_carbon_credits()
    apply_balance_bonus()
    deliver_crate_if_due()  # GG-22
    _auto_play_worst_case_region()
    resolve_crises()  # GG-4: before the grants, so a gamble sees the round's real result
    resolve_grants()  # GG-16
    offer_puzzles()  # GG-10: a region that went critical this round gets a sensor puzzle
    _record_round_events()
    if escalation_level(region.round_number) > level_before:
        _announce_escalation(escalation_level(region.round_number))
    check_run_end()
    check_challenge_end()  # GG-9: a ladder run ends after its last round
    if directing():
        director_after_round()  # GG-8
    after_friend_round()  # G-8
    _remember_buys()  # R4-THMO-9
    if not sandbox_is_active():
        note_checkpoint()  # G-8: the start of the new round can be handed to a friend
    # G-10: announce before render() so the balance flag is still set.
    document.getElementById("sr-announcer").innerText = (round_announcement() + " " + take_announcements()).strip()
    render()
    start_temperature_roll(temperature_before, region.temperature)  # GG-19
    _check_new_achievements_for_toast()


# R4-THMO-9: skip ahead three rounds, buying what was bought before, with one summary at the end.
SKIP_ROUNDS = 3
_SKIP_ORDER = ("preserve", "monitor", "output")  # protection first, so it wins when funds run short
_SKIP_NAMES = {"preserve": "Preservation", "monitor": "Monitoring", "output": "Output"}


def _skip_regions():
    return (("Region A", region), ("Region B", SECONDARY_REGIONS["b"]), ("Region C", SECONDARY_REGIONS["c"]))


def _units(counts):
    return ", ".join(f"{counts[c]} {_SKIP_NAMES[c]}" for c in _SKIP_ORDER if counts.get(c))


_SKIP_STORE = "thaw-last-buys"


def _skip_position():
    """Which point of which game this is, so remembered purchases are only reused where they were made."""
    return [region.round_number] + [round(r.temperature, 4) for _name, r in _skip_regions()]


def _remember_buys():
    """The last round's purchases are kept on this device (not in the save), so a reload still knows them."""
    buys = {name: r.last_buys for name, r in _skip_regions() if r.last_buys}
    _write_local_storage_item(_SKIP_STORE, json.dumps({"at": _skip_position(), "buys": buys}))


def _remembered_buys(name):
    try:
        data = json.loads(_read_local_storage_item(_SKIP_STORE) or "null")
        if not isinstance(data, dict) or data.get("at") != _skip_position():
            return {}
        return {c: n for c, n in data["buys"].get(name, {}).items()
                if c in _SKIP_NAMES and type(n) is int and 0 < n <= 100000}
    except (ValueError, TypeError, KeyError, AttributeError):
        return {}


def _skip_choices(name, r):
    """This round's purchases if there are any yet, else last round's."""
    return dict(r.round_buys or r.last_buys or _remembered_buys(name))


def skip_plan_text():
    parts = [f"{name}: {_units(_skip_choices(name, r))}" for name, r in _skip_regions() if _units(_skip_choices(name, r))]
    if not parts:
        return "Nothing was bought this round or last, so the skip only advances."
    return "Each round buys, as funds allow: " + "; ".join(parts) + "."


def _skip_figures(r):
    return (deg(r.temperature, plus=True), f"{r.feedback_dampening_fraction() * 100:.0f}%", str(int(r.funds)))


def skip_ahead():
    """Plays up to SKIP_ROUNDS ordinary rounds (the same invest() and Advance Round as the buttons) and returns one
    summary as JSON. It stops early if the run ends."""
    plan_text = skip_plan_text()
    choices = {name: _skip_choices(name, r) for name, r in _skip_regions()}
    before = {name: _skip_figures(r) for name, r in _skip_regions()}
    melting = {name: r.is_melting() for name, r in _skip_regions()}
    bought = {name: {} for name, _r in _skip_regions()}
    old_entries = list(science_log)
    seen = {id(entry) for entry in old_entries}
    first_round, ran, short = region.round_number, 0, False
    while ran < SKIP_ROUNDS and not runstate.run_over:
        for name, r in _skip_regions():
            for category in _SKIP_ORDER:
                want = choices[name].get(category, 0) - r.round_buys.get(category, 0)
                while want > 0 and r.invest(category):
                    want -= 1
                    bought[name][category] = bought[name].get(category, 0) + 1
                short = short or want > 0
        on_advance_round()
        ran += 1
    rows = []
    for name, r in _skip_regions():
        temp, damp, funds = _skip_figures(r)
        was_temp, was_damp, was_funds = before[name]
        status = "Melting" if r.is_melting() else "Stable"
        if r.is_melting() and not melting[name]:
            status = "Started melting"
        rows.append({
            "name": name, "temperature": f"{was_temp} to {temp}", "dampening": f"{was_damp} to {damp}",
            "funds": f"{was_funds} to {funds}", "status": status, "bought": _units(bought[name]) or "nothing",
        })
    return json.dumps({
        "ran": ran, "from": first_round, "to": region.round_number, "rows": rows, "plan": plan_text, "short": short,
        "over": bool(runstate.run_over),
        "log": [f"Round {e['round']}, Region {e['region']}: {e['text']}" for e in science_log if id(e) not in seen],
    })


def on_copy_settings_code(event=None):
    code = export_settings_code()
    document.getElementById("settings-code-input").value = code
    status = document.getElementById("settings-code-status")
    try:
        from js import navigator  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        navigator.clipboard.writeText(code)
        status.innerText = "Settings code copied. Paste it into Thaw on another device."
    except Exception:  # noqa: BLE001 -- no clipboard (tests, or a blocked page)
        status.innerText = "The code is in the box: select it and copy it."


def on_restore_settings_code(event=None):
    code = document.getElementById("settings-code-input").value
    result = import_settings_code(code)
    document.getElementById("settings-code-status").innerText = settings_code_message(result)
    if result is not None:
        render()


def on_settings_reset_click(event=None):
    """The page's 'Reset to Default' (settings.js handles its own switches) also clears this file's
    big-spend threshold."""
    set_confirm_threshold(0)
    render_confirm_threshold()


# --- G-8: challenge codes ----------------------------------------------------------------------------------------
def on_share_make(event=None):
    code, problem = make_code(selected_round())
    if code:
        document.getElementById("share-code").value = code
    share_message[0] = problem or "Code made. Copy it and send it to a friend; it holds numbers only."
    render()


def on_share_copy(event=None):
    code = document.getElementById("share-code").value
    try:
        from js import navigator  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        navigator.clipboard.writeText(code)
        share_message[0] = "Code copied." if code else "Make a code first."
    except Exception:  # noqa: BLE001 -- no clipboard (tests, or a blocked page)
        share_message[0] = "Select the code and copy it."
    render()


def on_share_take(event=None):
    """A bad code only changes the message: the board, the save and the sandbox are left alone."""
    text = document.getElementById("share-code").value
    if not str(text).strip() and friend() is not None:
        text = friend()["code"]
    challenge, problem = read_code(text)
    if challenge is None:
        share_message[0] = problem
    elif directing():
        share_message[0] = "Leave the Director sandbox first."
    else:
        take_over(live_state() if friend() is None else runstate.sandbox["real_state"], challenge)
        share_message[0] = f"You are at round {challenge['from']} of your friend's run. Your own game is set aside."
        document.getElementById("sr-announcer").innerText = share_message[0]
        _sync_sandbox_page()
    render()


def on_share_leave(event=None):
    director_leave()
    share_message[0] = "Your own game is back, exactly as you left it."
    document.getElementById("sr-announcer").innerText = share_message[0]
    _sync_sandbox_page()
    render()


# --- GG-8: the three functions shared/sandbox-mode.js calls through Pyodide ----------------------------------
def _sync_sandbox_page():
    """Tells shared/sandbox-mode.js to re-read sandbox_is_active() (its banner and button follow it)."""
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return
    shared = getattr(window, "NoyvjSandbox", None)
    if shared is not None:
        shared.sync()


def sandbox_enter():
    """The real game is set aside whole and a fresh sandbox game starts (the Director sandbox, GG-8)."""
    director_enter(live_state())
    render()
    return True


def sandbox_leave():
    """The real game comes back exactly as it was."""
    director_leave()
    render()
    return True


runstate.leave_sandbox_hook = lambda: (director_leave(), _sync_sandbox_page())
