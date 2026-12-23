"""The Daily dispatch panel (GC-3): the tap-to-order queue and a 24-hour picture of who runs when.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

The picture stacks the plants in queue order against one day's demand (a morning rise and an evening peak): solar only in
daylight, wind wobbling from hour to hour, the battery only at the peak. It is a picture: the round's money comes from the
order alone (grid_dispatch.py).
"""

import math

from js import document

import grid_runstate as runstate
from grid_dispatch import DISPATCH_MAX_PENALTY
from grid_newplants import NEW_PLANTS
from grid_rules import PLANT_CAPACITY, PLANT_LABEL
from grid_schematic import SCHEMATIC_COLOR
from grid_ui import action_of, button, panel_open, set_html

DISPATCH_WIDTH = 280
DISPATCH_HEIGHT = 100
DISPATCH_PEAK_HOURS = range(17, 22)
NEW_COLORS = {
    "offshore_wind": "#9fe0d0", "geothermal": "#c98a6b", "smr": "#b7c24a", "gas_capture": "#b08a5a", "green_hydrogen": "#66d19e",
    "battery": "#c3a6ff",
}


def dispatch_label(key):
    return NEW_PLANTS[key]["label"] if key in NEW_PLANTS else PLANT_LABEL[key]


def demand_shape(hour):
    """Demand through a day as a share of its peak."""
    morning = 0.2 * math.exp(-((hour - 8) ** 2) / 8)
    evening = 0.38 * math.exp(-((hour - 19) ** 2) / 6)
    day = 0.12 * max(0.0, math.sin(math.pi * (hour - 6) / 16))
    return min(1.0, 0.55 + morning + evening + day)


def availability(key, hour, wind):
    """How much of its capacity a plant kind can give in this hour (0 to 1)."""
    if key == "solar":
        return max(0.0, math.sin(math.pi * (hour - 6) / 12)) if 6 <= hour <= 18 else 0.0
    if key in ("wind", "offshore_wind"):
        return wind[hour]
    if key == "battery":
        return 1.0 if hour in DISPATCH_PEAK_HOURS else 0.0
    return 1.0


def wind_hours(state):
    """24 wind strengths for this round: a seeded wobble, smoothed."""
    rng = state.stream("dispatch")
    raw = [rng.random() for _ in range(26)]
    return [0.35 + 0.6 * (raw[h] + raw[h + 1] + raw[h + 2]) / 3 for h in range(24)]


def nameplate(state, key):
    if key in NEW_PLANTS:
        return state.new_nameplate(key)
    return state.plant_counts[key] * PLANT_CAPACITY[key]


def day_stack(state, order):
    """[(key, [top of its band for each of 24 hours])] and the demand for each hour, filling demand in queue order."""
    demand = [state.demand * demand_shape(h) for h in range(24)]
    wind = wind_hours(state)
    used = [0.0] * 24
    bands = []
    for key in order:
        size = nameplate(state, key)
        for hour in range(24):
            used[hour] += min(demand[hour] - used[hour], size * availability(key, hour, wind))
        bands.append((key, list(used)))
    return bands, demand


def day_svg(state, order):
    bands, demand = day_stack(state, order)
    top = max(max(demand), 1.0)

    def point(hour, value):
        return f"{4 + (DISPATCH_WIDTH - 8) * hour / 23:.1f},{DISPATCH_HEIGHT - 4 - (DISPATCH_HEIGHT - 8) * value / top:.1f}"

    parts = []
    floor = [0.0] * 24
    for key, tops in bands:
        shape = [point(h, tops[h]) for h in range(24)] + [point(h, floor[h]) for h in reversed(range(24))]
        color = SCHEMATIC_COLOR.get(key) or NEW_COLORS[key]
        parts.append(
            f'<polygon points="{" ".join(shape)}" fill="{color}" stroke="#0e1122" stroke-width="0.8">'
            f"<title>{dispatch_label(key)}</title></polygon>"
        )
        floor = tops
    line = " ".join(point(h, demand[h]) for h in range(24))
    parts.append(f'<polyline points="{line}" class="dispatch-demand"><title>Demand through the day</title></polyline>')
    peak = max(range(24), key=lambda h: demand[h])
    return (
        f'<svg viewBox="0 0 {DISPATCH_WIDTH} {DISPATCH_HEIGHT}" class="dispatch-svg" role="img" aria-label="One day, midnight '
        f'to midnight: demand peaks at {peak}:00 and the queued plants are stacked under it, first at the bottom">'
        f'{"".join(parts)}</svg>'
    )


def queue_text(state, order):
    if state.dispatch_skipped():
        return "Skipped this round: full revenue, as if the puzzle were off."
    if not order:
        return "Tap a plant to put it first in the queue."
    queue = ", ".join(f"{i + 1}. {dispatch_label(key)}" for i, key in enumerate(order))
    loss = state.dispatch_loss()
    if loss is None:
        return f"Queue so far: {queue}. A part queue changes nothing."
    if loss:
        return f"Queue: {queue}. Out of order: this round would lose {loss * 100:.0f}% of its revenue."
    return f"Queue: {queue}. Cheapest first: full revenue."


def body_html(state):
    intro = (
        "Optional. Queue your plants by running cost, cheapest first, with the battery last for the evening peak. Another "
        f"order loses up to {DISPATCH_MAX_PENALTY * 100:.0f}% of the round's revenue; no queue or a part queue loses nothing."
    )
    parts = [f'<p class="comparison-message">{intro}</p>']
    switch = button("toggle", "Turn the puzzle off" if state.dispatch_on else "Turn the puzzle on")
    if not state.dispatch_on:
        return "".join(parts) + f'<div class="panel-buttons">{switch}</div>'
    keys = state.dispatch_keys()
    order = state.dispatch_queue()
    if not keys:
        parts.append('<p class="comparison-message">Build a power plant first: there is nothing to queue.</p>')
    else:
        plants = "".join(
            button(f"add-{key}", f"{dispatch_label(key)} (cost {state.dispatch_cost(key)})", key in order) for key in keys
        )
        parts.append(f'<div class="panel-buttons" role="group" aria-label="Plants to queue">{plants}</div>')
        parts.append(f'<p class="comparison-message" role="status">{queue_text(state, order)}</p>')
        parts.append(day_svg(state, order))
        parts.append(
            '<p class="comparison-message">The line is one day\'s demand. Plants are stacked under it in queue order, the '
            "first at the bottom.</p>"
        )
    repeatable = any(key in keys for key in state.dispatch_last)
    controls = (
        button("undo", "Undo last", not order) + button("clear", "Clear", not order and not state.dispatch_skipped())
        + button("repeat", "Same as last time", not repeatable) + button("skip", "Skip this round", state.dispatch_skipped())
        + switch
    )
    parts.append(f'<div class="panel-buttons">{controls}</div>')
    if state.dispatch_message:
        parts.append(f'<p class="comparison-message">{state.dispatch_message} Rounds solved: {state.dispatch_solved}.</p>')
    return "".join(parts)


def render_dispatch():
    state = runstate.state
    summary = "Daily dispatch puzzle"
    if state.dispatch_on:
        summary += f": {state.dispatch_solved} solved"
    document.getElementById("dispatch-summary").innerText = summary
    if panel_open("dispatch-panel"):
        set_html("dispatch-body", body_html(state))


def apply_dispatch_action(event):
    """One delegated click in the panel. Returns True when something changed."""
    action = action_of(event)
    if not action:
        return False
    state = runstate.state
    if action.startswith("add-"):
        return state.dispatch_add(action[4:])
    if action == "toggle":
        state.toggle_dispatch()
        return True
    method = {"undo": state.dispatch_undo, "clear": state.dispatch_clear, "skip": state.dispatch_skip,
              "repeat": state.dispatch_repeat}.get(action)
    return method() if method else False
