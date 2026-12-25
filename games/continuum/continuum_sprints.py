"""Era sprints (R4-PO-5): the panel, the grid of medals, and starting and leaving a sprint.

A sprint runs on a separate town, set aside exactly the way the practice sandbox sets the real settlement aside
(runstate.sandbox_active stays True, so a save gets the real city and nothing else is earned or written), with
runstate.sprint_era naming the sprint: no free resources and no safety net. Medals go into the REAL settlement."""

from js import document

import sim
import sprints

import continuum_runstate as runstate
from continuum_founders import sync_name_input
from continuum_savestate import _SANDBOX_STASHED, _sandbox_restore_real, _sandbox_swap_in, get_state

INTRO = ("One era on its own, from the same small worn town every time: it knows everything from the eras before and "
         "nothing from its own. No clock. Your own city waits, untouched.")

render = None  # placeholder: continuum_renderer fills this in when it is imported (it comes later)


def _real_ui():
    real = runstate._sandbox_real
    return real["campaign"].ui if runstate.sprint_era is not None and real else runstate.campaign.ui


def sprint_start(era):
    """Sets the real settlement aside and starts a sprint in `era`. True when it is running."""
    if era not in sim.ERA_ORDER:
        return False
    if runstate.sandbox_active:  # leave a sandbox, watch or another sprint first
        _sandbox_restore_real()
    snapshot = get_state()
    runstate._sandbox_real = {
        "campaign": runstate.campaign,
        "snapshot": snapshot,
        "earned": list(snapshot["achievements_earned"]),
        "globals": {name: vars(runstate)[name] for name in _SANDBOX_STASHED},
        "compare": [],
    }
    runstate.sandbox_active = True
    runstate.sprint_era = era
    runstate.sprint_run = sprints.new_run(era)
    _sandbox_swap_in(sprints.start_campaign(era))
    runstate.sim_speed = 0
    runstate.season_progress = 0.0
    runstate._rewind_snapshot = None
    runstate.found_status = ""
    runstate.sprints_open = False
    sync_name_input()
    render()
    return True


def sprint_leave():
    """Back to the real city, exactly as it was. True when there."""
    if runstate.sprint_era is None:
        return True
    _sandbox_restore_real()
    render()
    return True


def sprint_after_season(score):
    """Called by the season loop while a sprint is running."""
    run = runstate.sprint_run
    if runstate.sprint_era is None or run is None:
        return
    if not sprints.after_season(run, score, runstate.state.population):
        return
    runstate.sim_speed = 0
    if run["medal"] is not None and sprints.keep_best(_real_ui(), run["era"], run["medal"]):
        runstate._sandbox_real["snapshot"].setdefault("ui", {})[sprints.KEY] = sprints.medals(_real_ui())


def _banner_text():
    run = runstate.sprint_run
    label = sim.ERA_LABEL[run["era"]]
    if not run["done"]:
        so_far = f" Average so far {sprints.average(run):.1f}." if run["seasons"] else ""
        return (f"{label} sprint, season {run['seasons']} of {sprints.SEASONS}.{so_far} "
                f"{sprints.goal_text(run['era'])}")
    if run["medal"] is None:
        why = "the town shrank" if runstate.state.population < sprints.START_PEOPLE else "no medal this time"
        return f"{label} sprint finished: average {sprints.average(run):.1f}, {why}. Try it again whenever you like."
    return (f"{label} sprint finished: {sprints.MEDAL_LABEL[run['medal']]} medal, average "
            f"{sprints.average(run):.1f}. The tile is filled.")


def _grid_html():
    held = sprints.medals(_real_ui())
    tiles = []
    for era in sim.ERA_ORDER:
        label = sim.ERA_LABEL[era]
        medal = held.get(era)
        mark = f"\u2605 {sprints.MEDAL_LABEL[medal]}" if medal else "\u25cb Empty"
        tiles.append(
            f'<div class="sprint-tile{" sprint-tile--filled" if medal else ""}"><p><strong>{label}</strong></p>'
            f'<p>{mark}</p><button type="button" class="secondary" data-act="sprint:{era}" '
            f'title="{sprints.goal_text(era)}">Play {label}</button></div>'
        )
    return (f'<p class="panel-label">Era sprints</p><p>{INTRO}</p><p>{len(held)} of {len(sim.ERA_ORDER)} tiles filled.</p>'
            f'<div class="sprint-grid">{"".join(tiles)}</div>')


def update_sprints_panel():
    banner = document.getElementById("sprint-banner")
    banner.hidden = runstate.sprint_era is None
    if runstate.sprint_era is not None:
        text = document.getElementById("sprint-banner-text")
        message = _banner_text()
        if text.innerText != message:
            text.innerText = message
    panel = document.getElementById("sprints-panel")
    toggle = document.getElementById("sprints-toggle-button")
    panel.hidden = not runstate.sprints_open
    toggle.setAttribute("aria-expanded", "true" if runstate.sprints_open else "false")
    if not runstate.sprints_open:
        return
    grid = document.getElementById("sprints-grid")
    html = _grid_html()
    if grid.innerHTML != html:
        grid.innerHTML = html


def on_toggle_sprints(event=None):
    runstate.sprints_open = not runstate.sprints_open
    update_sprints_panel()


def on_sprints_click(event=None):
    try:
        node = event.target.closest("[data-act]")
        kind, _, era = str(node.getAttribute("data-act")).partition(":")
    except Exception:  # noqa: BLE001 -- a click on empty space
        return
    if kind == "sprint":
        sprint_start(era)


def on_sprint_leave(event=None):
    sprint_leave()
