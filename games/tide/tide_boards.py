"""The harbour boards under the coastline: Rival harbours (GD-6), Reef Builder (GD-7) and Lucky Catch (GD-13).

`index.html` has only the empty `#tide-boards` container (the page is near its size cap); the three sections are built
here once, their bodies redrawn on every render() and clicks come through ONE listener on the container (`data-action`
and `data-arg` on each button, handled by `handle_board_action`)."""

from js import document

import tide_runstate as runstate
from tide_catch import _catch_ui, cast_the_net, catch_board_html, schedule_net_reset
from tide_chrome import announce
from tide_model_extras import REEF_TILES
from tide_reef import reef_board_html
from tide_rivals import check_rival_wins, rivals_board_html

BOARDS = (
    ("rivals-board", "Rival harbours", "Three computer-run neighbours, each on one fixed plan, drawn as faint coastline strips."),
    ("reef-board", "Reef Builder", "Plant corals with Reduction points; they grow, lift fishing yield and soften storm surge."),
    ("catch-board", "Lucky Catch", "A shoal waits after every third season; cast the net to log a species. No dice."),
)
_boards_ui = {"confirm": "", "season": 0}  # confirm: the rival whose 'replace this run' button is armed, for that season only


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
    if focused_id.startswith(("reef-tile-", "catch-cast", "rival-start-")):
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


def handle_board_action(action, arg, start_rival_run):
    """One click on a board button. `start_rival_run` is passed in by the click handler (it lives in tide_actions, which
    comes later in the module list). Returns True when something changed, so the caller redraws."""
    state = runstate.state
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
