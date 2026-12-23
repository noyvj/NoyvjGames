"""The harbour boards under the coastline: Rival harbours (GD-6), Reef Builder (GD-7) and Lucky Catch (GD-13).

`index.html` has only the empty `#tide-boards` container (the page is near its size cap); the three sections are built
here once, their bodies redrawn on every render() and clicks come through ONE listener on the container (`data-action`
and `data-arg` on each button, handled by `handle_board_action`)."""

from js import document

import tide_runstate as runstate
from tide_catch import _catch_ui, cast_the_net, catch_board_html, schedule_net_reset
from tide_charter import _charter_ui, charter_board_html, render_pier, set_pier, sync_tree
from tide_chrome import announce
from tide_model_extras import REEF_TILES
from tide_reef import reef_board_html
from tide_rivals import check_rival_wins, rivals_board_html
from tide_trials import (
    book_result, run_in_progress, open_levels, pending_trial, set_pending, sync_levels, trials_board_html,
)

BOARDS = (
    ("rivals-board", "Rival harbours", "Three computer-run neighbours, each on one fixed plan, drawn as faint coastline strips."),
    ("reef-board", "Reef Builder", "Plant corals with Reduction points; they grow, lift fishing yield and soften storm surge."),
    ("catch-board", "Lucky Catch", "A shoal waits after every third season; cast the net to log a species. No dice."),
    ("charter-board", "Harbor Charter", "Earn Charter Marks from finished runs, achievements and trial stars; spend them on run perks and pier styles."),
    ("trials-board", "Harbor Trials", "Ten hand-made starts with a par and a gold score, three stars each. Nothing is timed and every trial can be finished."),
)
_boards_ui = {"confirm": "", "season": 0}


def _ensure_boards():
    """Creates the three <details> sections inside #tide-boards the first time."""
    container = document.getElementById("tide-boards")
    if container is None:
        return None
    if container.getAttribute("data-built") != "true":
        container.setAttribute("data-built", "true")
        container.innerHTML = ""
        for board_id, title, blurb in BOARDS:
            section = document.createElement("details")
            section.id = board_id
            section.className = "section board-section"
            section.innerHTML = f'<summary>{title}</summary><p class="comparison-message">{blurb}</p>'
            body = document.createElement("div")
            body.id = f"{board_id}-body"
            section.appendChild(body)
            if board_id == "charter-board":  # the shared skill tree draws itself here, outside the redrawn body
                tree_host = document.createElement("div")
                tree_host.id = "charter-tree"
                section.appendChild(tree_host)
            container.appendChild(section)
    return container


def _redraw(body_id, html):
    """Replaces a board body and gives keyboard focus back to the control that had it (a redraw replaces every button)."""
    body = document.getElementById(body_id)
    if body is None:
        return
    focused = getattr(document, "activeElement", None)
    focused_id = getattr(focused, "id", "") if focused is not None else ""
    body.innerHTML = html
    if focused_id.startswith(("reef-tile-", "catch-cast", "rival-start-", "trial-", "trials-", "charter-")):
        again = document.getElementById(focused_id)
        if again is not None:
            again.focus()


def render_boards():
    if _ensure_boards() is None:
        return
    check_rival_wins()
    if _boards_ui["season"] != runstate.state.season:  # an armed replace-this-run button never outlives its season
        _boards_ui["confirm"], _boards_ui["season"] = "", runstate.state.season
    _redraw("rivals-board-body", rivals_board_html(_boards_ui["confirm"]))
    _redraw("reef-board-body", reef_board_html())
    _redraw("catch-board-body", catch_board_html())
    _redraw("charter-board-body", charter_board_html(_charter_ui["confirm"]))
    render_pier()
    sync_tree()
    book_result()  # GD-10: a finished trial keeps its best score before the board is drawn
    _redraw("trials-board-body", trials_board_html())
    sync_levels()


def handle_board_action(action, arg, start_rival_run, start_trial_run=None, start_charter_run=None):
    """One click on a board button. `start_rival_run` and `start_trial_run` are passed in by the click handler (they live in
    tide_actions, which comes later in the module list). Returns True when something changed, so the caller redraws."""
    state = runstate.state
    if action == "charter-pier":
        done = set_pier(arg)
        announce(f"Pier style: {arg}." if done else "That pier style is not unlocked yet.")
        return done
    if action == "charter-start":
        if start_charter_run is None:
            return False
        if not _charter_ui["confirm"] and run_in_progress():  # a started run is replaced: ask once
            _charter_ui["confirm"] = True
            return True
        _charter_ui["confirm"] = False
        return start_charter_run()
    if action != "charter-start":
        _charter_ui["confirm"] = False
    if action == "trials-open":
        open_levels()
        return True
    if action == "trial-cancel":
        set_pending("")
        announce("Kept the run on screen.")
        return True
    if action == "trial-confirm":
        if arg != pending_trial() or start_trial_run is None:
            return False
        set_pending("")
        return start_trial_run(arg)
    if action != "rival-start":
        _boards_ui["confirm"] = ""
    if action == "reef-plant":
        try:
            index = int(arg)
        except (TypeError, ValueError):
            return False
        done = 0 <= index < REEF_TILES and state.plant_coral(index)
        announce(f"Planted a coral on reef tile {index + 1}." if done else "That reef tile cannot be planted now.")
        return done
    if action == "catch-cast":
        species_id = cast_the_net()
        if species_id is None:
            announce("No shoal is waiting.")
            return False
        if _catch_ui["casting"]:
            schedule_net_reset()
        return True
    if action == "rival-start":
        if _boards_ui["confirm"] != arg and state.season > 1:
            _boards_ui["confirm"] = arg  # a started run is replaced: ask once
            return True
        _boards_ui["confirm"] = ""
        return start_rival_run(arg)
    return False
