"""The New technology panel (GC-5): one row per new plant type, locked until its career-tree node is bought.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_newplants import NEW_PLANT_ORDER, NEW_PLANTS
from grid_ui import action_of, button, panel_open, set_html


def plant_row_html(state, plant_type):
    spec = NEW_PLANTS[plant_type]
    count = state.new_plants[plant_type]
    name = spec["label"]
    head = f"<h4>{name}: {count} standing</h4>" if count or state.new_unlocked(plant_type) else f"<h4>{name} (locked)</h4>"
    emissions = "no emissions" if not spec["emissions"] else f"{spec['emissions'] * spec['capacity']:.0f} emissions a round"
    facts = (
        f"<p class=\"comparison-message\">{spec['capacity']} capacity, {emissions}, running cost {spec['upkeep']} a round "
        f"each. {spec['quirk']}</p>"
    )
    blocker = state.new_build_blocker(plant_type)
    if not state.new_unlocked(plant_type) and not count:
        return f'<div class="panel-row">{head}{facts}<p class="comparison-message">{blocker}</p></div>'
    cost = state.new_cost(plant_type)
    build = button(
        f"build-{plant_type}", f"Build {name} ({cost:.0f})", bool(blocker) or state.funds < cost, blocker.replace("'", "&#39;"),
    )
    retire = button(f"retire-{plant_type}", f"Retire {name}", count <= 0)
    note = f'<p class="comparison-message">{blocker}</p>' if blocker else ""
    return f'<div class="panel-row">{head}{facts}<div class="panel-buttons">{build}{retire}</div>{note}</div>'


def body_html(state):
    intro = (
        "New kinds of plant, unlocked with career points in the Career panel's upgrade tree. They never wear out, but each "
        "pays a running cost every round. The shadow grid and replay codes leave them out."
    )
    total = state.total_capacity()
    share = state.new_capacity() / total * 100 if total else 0.0
    supply = f"New technology supplies {state.new_capacity():.0f} of your capacity ({share:.0f}%)."
    if state.new_plant_message:
        supply += " " + state.new_plant_message
    rows = "".join(plant_row_html(state, t) for t in NEW_PLANT_ORDER)
    return f'<p class="comparison-message">{intro}</p><p class="comparison-message" role="status">{supply}</p>{rows}'


def render_newplants():
    state = runstate.state
    units = sum(state.new_plants.values())
    unlocked = sum(1 for t in NEW_PLANT_ORDER if state.new_unlocked(t))
    summary = "New technology"
    if units:
        summary += f": {units} plant{'s' if units != 1 else ''}"
    elif unlocked:
        summary += f": {unlocked} unlocked"
    document.getElementById("newplants-summary").innerText = summary
    if panel_open("newplants-panel"):
        set_html("newplants-body", body_html(state))


def apply_newplants_action(event):
    """Build or retire from a delegated click. Returns True when the grid changed."""
    action = action_of(event)
    if not action:
        return False
    verb, _, plant_type = action.partition("-")
    if plant_type not in NEW_PLANTS or verb not in ("build", "retire"):
        return False
    state = runstate.state
    return state.build_new_plant(plant_type) if verb == "build" else state.retire_new_plant(plant_type)
