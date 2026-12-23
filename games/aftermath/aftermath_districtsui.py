"""GE-8: the settlement districts grid, built in Python into the status area (so index.html does not grow).

Nine buttons in a 3x3 grid (one tab stop, arrow keys move between them), a line saying what the selected district holds and what
hits it, and four buttons to place or lift a resilience or growth unit there. Units you buy go to the selected district."""

from js import document

import aftermath_runstate as runstate
from aftermath_districts import (
    DEFAULT_DISTRICT, DISTRICT_HITS, DISTRICT_MITIGATION_PER_UNIT, DISTRICT_ORDER, DISTRICTS, move_cursor, placed,
)
from aftermath_persist import _el
from aftermath_rules import EVENT_LABEL, MAX_MITIGATION

DISTRICT_BUTTON_IDS = {f"district-{key}-button": key for key in DISTRICT_ORDER}
DISTRICT_ACTION_IDS = {
    "districts-place-res-button": ("place", "res"), "districts-lift-res-button": ("lift", "res"),
    "districts-place-grow-button": ("place", "grow"), "districts-lift-grow-button": ("lift", "grow"),
}
KIND_WORD = {"res": "resilience", "grow": "growth"}
ARROWS = {"ArrowUp": (-1, 0), "ArrowDown": (1, 0), "ArrowLeft": (0, -1), "ArrowRight": (0, 1)}


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def build_districts_panel():
    """Adds the panel to #status once, just above the 'before the next event' panel. Safe to call twice."""
    status = _el("status")
    if status is None or _el("districts-panel") is not None:
        return
    panel = _make("div", "districts-panel", "districts-panel")
    panel.hidden = True
    panel.setAttribute("role", "group")
    panel.setAttribute("aria-labelledby", "districts-heading")
    panel.appendChild(_make("p", "districts-heading", "meter-label", "Settlement districts"))
    panel.appendChild(_make("p", "districts-intro", "comparison-message"))
    grid = _make("div", "districts-grid", "districts-grid")
    grid.setAttribute("role", "group")
    grid.setAttribute("aria-label", "Settlement districts, three by three. Arrow keys move between districts.")
    for key in DISTRICT_ORDER:
        button = _make("button", f"district-{key}-button", "secondary district-button")
        button.setAttribute("type", "button")
        button.setAttribute("aria-pressed", "false")
        grid.appendChild(button)
    panel.appendChild(grid)
    selected = _make("p", "districts-selected", "comparison-message")
    selected.setAttribute("role", "status")
    selected.setAttribute("aria-live", "polite")
    panel.appendChild(selected)
    panel.appendChild(_make("p", "districts-pool", "comparison-message"))
    actions = _make("div", "districts-actions", "districts-actions")
    for button_id in DISTRICT_ACTION_IDS:
        button = _make("button", button_id, "secondary")
        button.setAttribute("type", "button")
        actions.appendChild(button)
    panel.appendChild(actions)
    anchor = _el("event-actions")
    insert = getattr(status, "insertBefore", None)
    if insert is not None and anchor is not None:
        insert(panel, anchor)
    else:
        status.appendChild(panel)


def district_summary(run, key):
    """'Harbor: resilience 2 (shields 60% when hit), growth 1' for one district."""
    spec = DISTRICTS[key]
    res, grow = run.layout["res"][key], run.layout["grow"][key]
    shield = min(MAX_MITIGATION, DISTRICT_MITIGATION_PER_UNIT * res) * 100
    return f"{spec['label']}: resilience {res} (shields {shield:.0f}% when hit), growth {grow}"


def _next_hits(run):
    event = None if run.fogged() else run.next_event_type()  # FY-34
    return DISTRICT_HITS.get(event, ()) if event else ()


def render_districts():
    """Redraws the grid from the live run; hidden in a classic run."""
    panel = _el("districts-panel")
    if panel is None:
        return
    run = runstate.run
    panel.hidden = run.layout is None
    if panel.hidden:
        return
    cursor = run.district_cursor if run.district_cursor in DISTRICTS else DEFAULT_DISTRICT
    hits = _next_hits(run)
    event = run.next_event_type()
    intro = _el("districts-intro")
    if intro is not None:
        intro.innerText = (
            "Units you buy go to the selected district. An event hits three districts and shares its damage between them: "
            "resilience in a hit district shields it, and growth in a hit district pays half that event. "
            + ("The fog hides which districts the next event hits." if run.fogged() else
               f"Next: {EVENT_LABEL[event]} hits {', '.join(DISTRICTS[k]['label'] for k in hits)}." if event else "The run is over.")
        )
    for key in DISTRICT_ORDER:
        button = _el(f"district-{key}-button")
        if button is None:
            continue
        res, grow = run.layout["res"][key], run.layout["grow"][key]
        spec = DISTRICTS[key]
        hit_word = " (hit next)" if key in hits else ""
        button.innerText = f"{spec['icon']} {spec['label']}{hit_word}\nR {res} \u00b7 G {grow}"
        button.setAttribute("aria-label", district_summary(run, key) + (", hit by the next event" if hit_word else ""))
        button.setAttribute("aria-pressed", "true" if key == cursor else "false")
        button.setAttribute("tabindex", "0" if key == cursor else "-1")  # one tab stop; arrow keys move within the grid
        button.className = "secondary district-button" + (" district-button--hit" if key in hits else "")
    selected = _el("districts-selected")
    if selected is not None:
        selected.innerText = f"Selected: {district_summary(run, cursor)}. {DISTRICTS[cursor]['blurb']}"
    pool = _el("districts-pool")
    if pool is not None:
        res_pool, grow_pool = run.district_pool("res"), run.district_pool("grow")
        pool.innerText = (
            f"Placed: {placed(run.layout, 'res')} resilience, {placed(run.layout, 'grow')} growth. "
            f"Unplaced: {res_pool} resilience, {grow_pool} growth (unplaced units do nothing until you place them)."
        )
    label = DISTRICTS[cursor]["label"]
    for button_id, (action, kind) in DISTRICT_ACTION_IDS.items():
        button = _el(button_id)
        if button is None:
            continue
        word = KIND_WORD[kind]
        text = f"Place a {word} unit in {label}" if action == "place" else f"Lift a {word} unit out of {label}"
        button.innerText = text
        button.disabled = run.is_complete() or (run.district_pool(kind) < 1 if action == "place" else run.layout[kind][cursor] < 1)


def select_district(key):
    run = runstate.run
    if run.layout is None or key not in DISTRICTS:
        return False
    run.district_cursor = key
    return True


def move_selection(key_name):
    """An arrow key: moves the selection one district. Returns the new district, or None for any other key."""
    step = ARROWS.get(key_name)
    run = runstate.run
    if step is None or run.layout is None:
        return None
    run.district_cursor = move_cursor(run.district_cursor, *step)
    return run.district_cursor


def act_on_selected(action, kind):
    """Place or lift one unit in the selected district. Returns True when something moved."""
    run = runstate.run
    if run.layout is None:
        return False
    return run.place_unit(kind, run.district_cursor) if action == "place" else run.lift_unit(kind, run.district_cursor)
