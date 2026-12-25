"""Panels that start a special scenario (the deck-play mount): the island rescue."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_callouts import _confirm_dialog_ask
from grid_deck import btn, notice, panel, para, redraw_page
from grid_island import ISLAND, STAGES, check_island, island_active, island_ending
from grid_moon import moon_status_text
from grid_runs import _start_new_run


def start_scenario(scenario_id, label, then_redraw):
    """Put a special scenario on a fresh grid. Asks first when the current run has been played."""
    def go():
        if not runstate.state.unstarted() and not runstate.sandbox_active:
            _start_new_run()
        runstate.state.apply_scenario(scenario_id)
        then_redraw()

    if runstate.state.unstarted() or runstate.sandbox_active:
        go()
        return
    _confirm_dialog_ask(
        action_id=f"grid-start-{scenario_id}",
        message=f"Start {label}? Your grid is replaced by a new run. Career points, records and achievements are kept.",
        confirm_label="Start",
        on_confirm=go,
    )


@notice
def island_notice():
    state = runstate.state
    if not island_active(state):
        return ""
    if state.island_stage >= len(STAGES):
        return para("Island rescue complete. " + island_ending(state), "callout")
    name, task, _check, voice, _after = STAGES[state.island_stage]
    return para(f"Island rescue, stage {state.island_stage + 1} of {len(STAGES)}: {name}. {task}", "callout")


def island_body():
    state = runstate.state
    out = para("A storm cut the power to Little Motu. Rebuild its grid from nothing, one need at a time. No clock: "
               "take as many rounds as you like, and nothing can be lost.")
    out += btn("island-start", "Set out for the island", disabled=island_active(state) and state.unstarted())
    if not island_active(state):
        out += "<ul>" + "".join(f"<li><strong>{v[0]}:</strong> {v[1]}</li>" for _n, _t, _c, v, _a in STAGES) + "</ul>"
        return out
    for index, (name, task, _check, voice, after) in enumerate(STAGES):
        if index < state.island_stage:
            out += f'<div class="deck-row"><strong>{name}: done.</strong> {after[0]}: {after[1]}</div>'
        elif index == state.island_stage:
            out += f'<div class="deck-row"><strong>{name}.</strong> {task}<br>{voice[0]}: {voice[1]}</div>'
    if state.island_stage >= len(STAGES):
        out += para(island_ending(state), "status-line")
    return out


@on_after_action
def island_progress():
    check_island(runstate.state)


def _start_island(arg, value):
    start_scenario(ISLAND, "the island rescue", redraw_page)


panel("island-panel", "deck-play", "Island rescue", island_body, actions={"island-start": _start_island})


@notice
def moon_notice():
    text = moon_status_text(runstate.state)
    return para(text, "status-line") if text else ""
