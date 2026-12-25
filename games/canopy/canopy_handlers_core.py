"""Click handlers for plots and regions (clear, replant, tend, names, undo, hotkeys, survey queue)."""

import json

import canopy_runstate as runstate
from canopy_clearcut import CLEAR_CUT_BONUS, _note_harvester_badge
from canopy_expedition import expedition_payout_multiplier
from canopy_forecast import _hotkey_refusal, render_announcer
from canopy_gridview import last_payback
from canopy_hazards import relieve_blight
from canopy_helpers import _announce, _buzz, _log_event, _plot_ref, _write_local_storage_item, plot_coordinate_label
from canopy_plot import payback_line, payback_seasons
from canopy_plotsheet import close_plot_sheet
from canopy_records import PERSONAL_BEST_STORAGE_KEY, personal_best, reveal_next_find
from canopy_regions import note_wetland_wildlife, wetland_plot_coordinate_label, wetland_plot_flooded
from canopy_renderer import render, reset_session
from canopy_rescue import forget_displaced
from canopy_rules import (
    ACCRUING_STATES, BARE, CLEAR_CUT_HEAL_TICKS, DIFFICULTY_NORMAL, RECOVERED, REPLANTING, SCENARIO_NONE, SEASON_CYCLE_TICKS, SPECIES,
    SPECIES_MANGROVE, SPECIES_STANDARD, species_planted,
)
from canopy_stakeholders import stakeholder_faces
from canopy_survey import _leave_survey_mode, _survey_find, survey_can_queue, survey_queue
from canopy_tend import (
    _arm_action_undo, _arm_undo, _clean_name, _event_value, _tendable, _tended_plot, render_tend_panel, render_undo_chip,
)
from canopy_worldvars import (
    CHALLENGE_NONE, FOREST_NAME_MAX, NICKNAME_MAX, PACE_NORMAL, TEND_DURATION_TICKS, request_history, tend_queue,
)


def on_highland_clear(event=None):
    if runstate.highland_selected_index is None or runstate.quiet_grove:
        return
    payout = runstate.highland_plots[runstate.highland_selected_index].clear()
    if payout is not None:
        runstate.highland_income += payout
    render()


def on_highland_replant(event=None):
    if runstate.highland_selected_index is None:
        return
    if runstate.highland_plots[runstate.highland_selected_index].replant():
        _buzz()
    render()


def on_wetland_clear(event=None):
    if runstate.wetland_selected_index is None or runstate.quiet_grove:
        return
    payout = runstate.wetland_plots[runstate.wetland_selected_index].clear()
    if payout is not None:
        runstate.wetland_income += payout
    render()


def on_wetland_replant(event=None):
    if runstate.wetland_selected_index is None:
        return
    if wetland_plot_flooded(runstate.wetland_selected_index):  # GB-24: no seedlings under water
        _announce("That plot is under water: plant a mangrove, or wait for the tide to turn.")
        return
    if runstate.wetland_plots[runstate.wetland_selected_index].replant():
        _buzz()
    render()


def on_wetland_mangrove(event=None):
    """GB-24: plants a mangrove, which only takes root on a bare plot that is under water right now."""
    if runstate.wetland_selected_index is None or not wetland_plot_flooded(runstate.wetland_selected_index):
        _announce("Mangroves are planted on flooded plots: wait for this plot to go under water.")
        return False
    plot = runstate.wetland_plots[runstate.wetland_selected_index]
    if plot.replant(species=SPECIES_MANGROVE):
        _log_event("replant", f"Planted a mangrove on wetland plot {wetland_plot_coordinate_label(plot.index)}", None)
        note_wetland_wildlife()
    render()
    return True


def tend_plot(index=None):
    """GB-4: a short growth boost (TEND_GROWTH_MULTIPLIER for
    TEND_DURATION_TICKS ticks; a replanting plot recovers an extra tick per
    tick) on one plot, then a TEND_COOLDOWN_TICKS cooldown. `index` is the
    hovered plot (the "T" key); without one it uses the selected plot."""
    if index is None:
        index = runstate.selected_index
    if isinstance(index, bool) or not isinstance(index, (int, float)) or index != index:
        index = None
    else:
        index = int(index)
    if index is None or not (0 <= index < len(runstate.plots)):
        runstate._tend_message = "Hover or select a plot first."
        render_tend_panel()
        return False
    plot = runstate.plots[index]
    if _tended_plot() is not None or runstate.tend_cooldown_ticks > 0:
        runstate._tend_message = ""
        render_tend_panel()
        return False
    if not _tendable(plot):
        runstate._tend_message = "A bare plot has nothing to tend yet: replant it first."
        render_tend_panel()
        return False
    _start_tend(index)
    render()
    return True


def _start_tend(index):
    """Starts Tend on a plot that is ready for it (no redraw)."""
    if index in tend_queue:
        tend_queue.remove(index)
    runstate.plots[index].tend_ticks_left = TEND_DURATION_TICKS
    relieve_blight(index)  # GB-7
    runstate.tends_done += 1  # GB-9: counts toward a Ranger contract
    plot = runstate.plots[index]
    if plot.state in ACCRUING_STATES and plot.maturity_fraction() >= 1.0:  # R4-PC-8: a grown plot turns something up
        reveal_next_find(index)
    runstate._tend_message = ""
    _log_event("tend", f"Tended {_plot_ref(index)}", index)


# --- R4-CAMO-2 / R4-CAMO-10: the Tend queue (a swipe, a row or the whole forest) --------------------------------
# Tend keeps its one-plot-at-a-time rule and its rest; the queue only starts the next one for you.

def _queueable(index):
    if not 0 <= index < len(runstate.plots):
        return False
    plot = runstate.plots[index]
    return not plot.blocked and _tendable(plot) and plot.tend_ticks_left == 0 and index not in tend_queue


def process_tend_queue():
    """Starts Tend on the next queued plot when Tend is free. Returns True when it started one."""
    if not tend_queue or runstate.survey_mode or _tended_plot() is not None or runstate.tend_cooldown_ticks > 0:
        return False
    while tend_queue:
        index = tend_queue.pop(0)
        if _queueable(index):
            _start_tend(index)
            return True
    return False


def queue_tend(indices):
    """Queues Tend on these plots in order (a list, or "3,4,5" from the page). Returns how many were added."""
    if isinstance(indices, str):
        indices = [int(part) for part in indices.split(",") if part.strip().isdigit()]
    added = 0
    for index in indices:
        if _queueable(index):
            tend_queue.append(index)
            added += 1
    if added:
        process_tend_queue()
        _announce(f"Tend queued for {added} plot{'s' if added != 1 else ''}.")
    render()
    return added


def queue_tend_row(index=None):
    """Queues the whole row of a plot (the selected one by default), left to right."""
    if index is None:
        index = runstate.selected_index
    if index is None or not 0 <= index < len(runstate.plots):
        runstate._tend_message = "Select a plot to choose its row."
        render_tend_panel()
        return 0
    first = index - index % runstate.GRID_COLS
    return queue_tend(range(first, min(first + runstate.GRID_COLS, len(runstate.plots))))


def queue_tend_all():
    """R4-CAMO-10: queues Tend on every standing or recovering plot (recovering ones first, they gain the most) and
    says in one short line what that changed. Nothing about Tend itself changes: one plot at a time."""
    order = sorted(range(len(runstate.plots)), key=lambda i: runstate.plots[i].state != REPLANTING)
    bare = sum(1 for plot in runstate.plots if not plot.blocked and plot.state == BARE)
    added = queue_tend(order)
    if added:
        text = f"Queued Tend for {added} plot{'s' if added != 1 else ''}. Tend works on one plot at a time, so the queue carries on by itself."
    else:
        text = "Nothing new to queue: every standing plot is already tended or waiting."
    if bare:
        text += f" {bare} bare plot{'s' if bare != 1 else ''} skipped: replant first."
    return text


def clear_tend_queue():
    """Empties the queue; a Tend already running carries on."""
    had = len(tend_queue)
    del tend_queue[:]
    if had:
        render()
    return had


def tend_queue_length():
    return len(tend_queue)


def on_tend(event=None):
    tend_plot()


def set_forest_name(value):
    cleaned = _clean_name(value, FOREST_NAME_MAX)
    if cleaned == runstate.forest_name:
        return False
    runstate.forest_name = cleaned
    if cleaned:
        _log_event("name", f"The forest was named {cleaned}")
    render()
    return True


def set_plot_nickname(value):
    """Nicknames the adopted plot (B27); ignored when no plot is adopted."""
    if runstate.adopted_plot_index is None:
        return False
    cleaned = _clean_name(value, NICKNAME_MAX)
    if cleaned == runstate.adopted_plot_nickname:
        return False
    runstate.adopted_plot_nickname = cleaned
    if cleaned:
        _log_event(
            "name",
            f"{plot_coordinate_label(runstate.adopted_plot_index)} is now known as {cleaned}",
            runstate.adopted_plot_index,
        )
    render()
    return True


def on_forest_name_change(event=None):
    set_forest_name(_event_value(event))


def on_plot_nickname_change(event=None):
    set_plot_nickname(_event_value(event))


def undo_last_clear(event=None):
    """Restores the plot cleared in the last UNDO_WINDOW_MS (not in Ranger
    difficulty). Only valid while that plot is still bare from that clear."""
    snapshot = runstate._undo_snapshot
    if snapshot is None:
        return False
    runstate._undo_snapshot = None
    kind = snapshot.get("kind", "clear")
    if kind == "replant":
        return _undo_replant(snapshot)
    if kind == "preserve":
        return _undo_decline(snapshot)
    plot = runstate.plots[snapshot["plot"]]
    if plot.state != BARE or plot.clear_count != snapshot["clear_count_after"]:
        render_undo_chip()
        return False
    plot.__dict__.update(snapshot["fields"])
    forget_displaced(plot.index)  # R4-PC-1: its animal never had to leave
    for other, scars in zip(runstate.plots, snapshot.get("scars_before", [])):
        other.scars = scars
    if personal_best["income"] <= runstate.total_income + 1e-9 and personal_best["income"] > snapshot["best_income_before"]:
        # The undone payout had just set the income record: take the record back too.
        personal_best["income"] = snapshot["best_income_before"]
        _write_local_storage_item(PERSONAL_BEST_STORAGE_KEY, json.dumps(personal_best))
    runstate.total_income = max(0.0, runstate.total_income - snapshot["payout"])
    if snapshot.get("cut"):
        runstate.clear_cuts_total = max(0, runstate.clear_cuts_total - 1)
    runstate.season_cleared = snapshot["season_cleared_before"]
    if snapshot["log_entry"] in runstate.forest_log:
        runstate.forest_log.remove(snapshot["log_entry"])
    _log_event("preserve", f"Took back the clear: {_plot_ref(plot.index)} is standing again", plot.index)
    render()
    return True


def _undo_replant(snapshot):
    """R4-CA-9: takes a replant back, as long as the plot has not been cleared again since."""
    plot = runstate.plots[snapshot["plot"]]
    if plot.state not in (REPLANTING, RECOVERED) or plot.clear_count != snapshot["clear_count_after"]:
        render_undo_chip()
        return False
    plot.__dict__.update(snapshot["fields"])
    runstate.total_replants = max(0, runstate.total_replants - 1)
    if snapshot["log_entry"] in runstate.forest_log:
        runstate.forest_log.remove(snapshot["log_entry"])
    species_planted.clear()
    species_planted.update(snapshot["species_planted_before"])
    _log_event("preserve", f"Took back the replant: {_plot_ref(plot.index)} is bare again", plot.index)
    render()
    return True


def _undo_decline(snapshot):
    """R4-CA-9: takes back a Decline: the request waits again, as long as no newer one has arrived."""
    if runstate.pending_stakeholder_request is not None:
        render_undo_chip()
        return False
    plot = runstate.plots[snapshot["plot"]]
    runstate.pending_stakeholder_request = dict(snapshot["request"])
    plot.requests_survived = snapshot["requests_survived"]
    runstate.community_relations = snapshot["relations"]
    runstate.community_relations_min_ever = snapshot["relations_min"]
    runstate.stakeholder_declines_count = max(0, runstate.stakeholder_declines_count - 1)
    request_history[:] = snapshot["history"]
    stakeholder_faces.clear()
    stakeholder_faces.update(snapshot["faces"])
    for entry in snapshot["log_entries"]:
        if entry in runstate.forest_log:
            runstate.forest_log.remove(entry)
    _log_event("preserve", f"Took back the decline: the request for {_plot_ref(plot.index)} is waiting again", plot.index)
    render()
    return True


def hotkey_clear_cut_selected(event=None):
    """K: clear-cuts the selected plot (select one first, the same deliberate two steps as C)."""
    if runstate.selected_index is None:
        _announce("No plot selected. Select a plot with Enter or a click, then press K to clear-cut it")
        render_announcer()
        return False
    before = runstate.plots[runstate.selected_index].state
    on_clear_cut()
    changed = runstate.plots[runstate.selected_index].state != before
    if not changed and runstate.selected_index is not None and not runstate.survey_mode:
        _announce(_hotkey_refusal(runstate.selected_index, "cut"))
        render_announcer()
    return changed


def hotkey_clear_selected(event=None):
    """C: clears the selected plot (select one first: a deliberate two-step so a stray key cannot fell a tree)."""
    if runstate.selected_index is None:
        _announce("No plot selected. Select a plot with Enter or a click, then press C to clear it")
        render_announcer()
        return False
    before = runstate.plots[runstate.selected_index].state
    on_clear()
    changed = runstate.plots[runstate.selected_index].state != before
    if not changed and not (runstate.survey_mode and survey_queue):
        _announce(_hotkey_refusal(runstate.selected_index, "clear"))
        render_announcer()
    return changed


def hotkey_replant_selected(event=None):
    """R: replants the selected bare plot."""
    if runstate.selected_index is None:
        _announce("No plot selected. Select a plot with Enter or a click, then press R to replant it")
        render_announcer()
        return False
    before = runstate.plots[runstate.selected_index].state
    on_replant()
    changed = runstate.plots[runstate.selected_index].state != before
    if not changed and not (runstate.survey_mode and survey_queue):
        _announce(_hotkey_refusal(runstate.selected_index, "replant"))
        render_announcer()
    return changed


def on_pace_change(event=None):
    if event is None:
        return
    reset_session(pace=event.target.value)


def on_clear(event=None):
    _manual_clear(cut=False)


def _manual_clear(cut):
    """Clear (or, with cut=True, the GB-21 clear-cut) on the selected main-forest plot."""
    if runstate.selected_index is None:
        return
    if runstate.quiet_grove:  # R4-PC-3: nothing can be lost here
        _announce("Quiet Grove: nothing is cleared here. Turn it off in Activities to clear a plot.")
        return
    if runstate.survey_mode:  # B-13: planning only, nothing happens until Commit
        if cut:
            _announce("Clear-cut is not part of a Survey plan. Use Clear, or leave Survey mode first")
            return
        queue_survey_action("clear", runstate.selected_index)
        return
    if runstate.selected_index == runstate.heart_tree_index:
        return  # GB-8: the Heart Tree is never felled
    plot = runstate.plots[runstate.selected_index]
    before_fields = dict(plot.__dict__)
    scars_before = [p.scars for p in runstate.plots]  # R4-CA-11
    best_income_before = personal_best["income"]
    seasons = payback_seasons(plot) if plot.value > 0 else 0  # R4-CA-13: worked out before the tree goes
    payout = plot.clear_cut() if cut else plot.clear()
    if payout is not None:
        if seasons != 0:
            last_payback[plot.index] = payback_line(payout, seasons)
        bonus = payout - payout / (1 + CLEAR_CUT_BONUS) if cut else 0.0
        payout *= expedition_payout_multiplier()  # GB-3: the Expedition's Trade route upgrade (1.0 outside one)
        runstate.total_income += payout
        if cut:  # GB-21
            runstate.clear_cuts_total += 1
            _log_event(
                "clear",
                f"Clear-cut {_plot_ref(runstate.selected_index)} for {payout:.1f} income (+{bonus:.1f} bonus); its soil dips and heals over about {CLEAR_CUT_HEAL_TICKS // SEASON_CYCLE_TICKS} seasons",
                runstate.selected_index,
            )
        else:
            _log_event("clear", f"Cleared {_plot_ref(runstate.selected_index)} for {payout:.1f} income", runstate.selected_index)
        was_cleared = runstate.season_cleared
        runstate.season_cleared = True  # GB-30
        _arm_undo(runstate.selected_index, before_fields, payout, runstate.forest_log[-1], was_cleared, best_income_before, cut=cut)  # GB-18
        if runstate._undo_snapshot is not None:
            runstate._undo_snapshot["scars_before"] = scars_before
        if cut:
            _note_harvester_badge()
    render()


def on_clear_cut(event=None):
    _manual_clear(cut=True)


def on_replant(event=None):
    if runstate.selected_index is None:
        return
    if runstate.survey_mode:  # B-13
        queue_survey_action("replant", runstate.selected_index)
        return
    plot = runstate.plots[runstate.selected_index]
    before_fields, species_before = dict(plot.__dict__), set(species_planted)
    if plot.replant(species=runstate.species_choice if runstate.species_choice != SPECIES_MANGROVE else None):  # GB-6
        runstate.total_replants += 1
        _buzz()  # R4-CAMO-3
        if runstate.species_choice != SPECIES_STANDARD:
            species_planted.add(runstate.species_choice)
        label = SPECIES[runstate.species_choice]["label"].lower() if runstate.species_choice != SPECIES_STANDARD else ""
        _log_event("replant", f"Replanted {_plot_ref(runstate.selected_index)}" + (f" with {label}" if label else ""), runstate.selected_index)
        _arm_action_undo("replant", plot.index, fields=before_fields, clear_count_after=plot.clear_count,
                         log_entry=runstate.forest_log[-1], species_planted_before=species_before)  # R4-CA-9
    render()


def start_new_forest():
    """A new, empty forest from the forest menu: the plain starting game (normal grid, difficulty and pace, no
    challenge, scenario, level, custom layout or expedition). Meta-progress (levels done, Seed Vault, bests) and
    achievements belong to the browser, not to one forest, and are untouched."""
    return reset_session(
        grid_size="normal", difficulty=DIFFICULTY_NORMAL, challenge=CHALLENGE_NONE, pace=PACE_NORMAL,
        scenario=SCENARIO_NONE, level=None, layout=None, expedition=None,
    )


def queue_survey_action(kind, plot=None):
    """Adds an action to the plan; asking again for the same action takes it back out. Returns True if the plan changed."""
    if not runstate.survey_mode:
        return False
    if kind == "decline" and plot is None and runstate.pending_stakeholder_request is not None:
        plot = runstate.pending_stakeholder_request["plot_index"]
    if plot is None:
        return False
    existing = _survey_find(kind, plot)
    if existing is not None:
        survey_queue.remove(existing)
        # Taking a clear back out also removes a replant that depended on it.
        if kind == "clear":
            dependent = _survey_find("replant", plot)
            if dependent is not None and runstate.plots[plot].state != BARE:
                survey_queue.remove(dependent)
        render()
        return True
    allowed, reason = survey_can_queue(kind, plot)
    if not allowed:
        _announce(reason)
        return False
    survey_queue.append({"kind": kind, "plot": plot})
    render()
    return True


def enter_survey_mode(event=None):
    runstate.survey_mode = True
    survey_queue.clear()
    close_plot_sheet()
    render()


def cancel_survey(event=None):
    _leave_survey_mode()
    render()
