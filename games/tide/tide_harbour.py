"""Draws the harbour panels inside the empty `#tide-harbour` container (index.html is near its size cap): groups of
`<details>`, one per registered section. A body is rewritten only when its HTML changed, so focus, sliders and fetched
facts survive other redraws. Clicks and changes arrive through one listener each (see tide_handlers.py)."""

from js import document

import tide_runstate as runstate
from tide_keep import SECTIONS

GROUPS = (
    ("works", "Harbour works"),
    ("life", "Harbour life"),
    ("puzzles", "Puzzle shed"),
    ("shelves", "Shelves and collections"),
    ("views", "Harbour views"),
)
_built = {"container": None, "html": {}}
DECORATORS = []  # functions run after the panels, for marks on other parts of the page (fog, chart look)


def _ensure():
    container = document.getElementById("tide-harbour")
    if container is None:
        return None
    if _built["container"] is not container or container.getAttribute("data-built") != "true":
        _built["container"], _built["html"] = container, {}
        container.setAttribute("data-built", "true")
        container.innerHTML = ""
        for group_id, group_title in GROUPS:
            group = document.createElement("details")
            group.id = f"harbour-group-{group_id}"
            group.className = "section harbour-group"
            group.innerHTML = f"<summary>{group_title}</summary>"
            for sid, entry in SECTIONS.items():
                if entry["group"] != group_id:
                    continue
                panel = document.createElement("details")
                panel.id = f"hb-{sid}"
                panel.className = "harbour-panel"
                panel.innerHTML = f'<summary>{entry["title"]}</summary><p class="comparison-message">{entry["blurb"]}</p>'
                body = document.createElement("div")
                body.id = f"hb-{sid}-body"
                panel.appendChild(body)
                group.appendChild(panel)
            container.appendChild(group)
    return container


def render_harbour():
    if _ensure() is None:
        return
    for decorate in DECORATORS:  # first, so what they collect shows on this redraw
        decorate(runstate.state)
    focused = getattr(document, "activeElement", None)
    focused_id = getattr(focused, "id", "") if focused is not None else ""
    for sid, entry in SECTIONS.items():
        body = document.getElementById(f"hb-{sid}-body")
        if body is None:
            continue
        html = entry["body"](runstate.state)
        if _built["html"].get(sid) != html:
            _built["html"][sid] = html
            body.innerHTML = html
            if focused_id and (focused_id.startswith(f"hb-{sid}-") or f'id="{focused_id}"' in html):
                again = document.getElementById(focused_id)
                if again is not None:
                    again.focus()


def handle_harbour(action, arg):
    """"section:name" plus an argument; returns (handled, sentence)."""
    sid, _, name = str(action).partition(":")
    entry = SECTIONS.get(sid)
    if entry is None or entry["act"] is None:
        return False, ""
    return True, entry["act"](runstate.state, name, "" if arg is None else str(arg)) or ""


def handle_harbour_live(action, value):
    """A slider or field being moved: updates one readout without a redraw."""
    sid, _, name = str(action).partition(":")
    entry = SECTIONS.get(sid)
    if entry is None or entry["live"] is None:
        return False
    target_id, text = entry["live"](name, str(value))
    el = document.getElementById(target_id)
    if el is not None:
        el.innerText = text
    return True
