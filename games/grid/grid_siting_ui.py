"""GC-7 the siting map on the page: the on/off button, the tiles, what the picked tile does and the line button, built
once into #map-body. Clicks are handled in grid_extras_handlers.py; the rules are grid_siting.py."""

from js import document
from pyodide.ffi import create_proxy

import grid_runstate as runstate
from grid_rules import (
    GENERATION_TYPES, MAP_BESIDE_CITY_COST, MAP_LINE_COST, MAP_NEAR_STEPS, MAP_SIZE, MAP_TERRAIN_ICON, MAP_TILE_ROOM,
    PLANT_ICON, PLANT_LABEL, RENEWABLE_TYPES,
)
from grid_siting import TILES


def _element(tag, element_id, class_name, text=""):
    item = document.createElement(tag)
    item.id = element_id
    item.className = class_name
    if text:
        item.innerText = text
    return item


def _button(parent, element_id, class_name, on_click):
    button = _element("button", element_id, class_name)
    button.setAttribute("type", "button")
    button.addEventListener("click", create_proxy(on_click))
    parent.appendChild(button)
    return button


def build_map(on_toggle, make_tile_handler, on_line):
    """Called once from wire_extras_listeners()."""
    body = document.getElementById("map-body")
    body.appendChild(_element(
        "p", "map-intro", "comparison-message",
        f"Every power plant stands on a tile. Ridges suit wind, deserts solar, rivers hydro. More than {MAP_NEAR_STEPS} "
        f"steps from the city a plant delivers 80% unless you run a line. Coal or nuclear next to the city costs "
        f"{MAP_BESIDE_CITY_COST} funds a round each. Pick a tile, then use a plant's Build button."))
    _button(body, "map-toggle-button", "secondary", on_toggle)
    body.appendChild(_element("p", "map-status", "comparison-message"))
    grid = _element("div", "map-grid", "map-grid")
    grid.setAttribute("role", "group")
    grid.setAttribute("aria-label", "Regional map")
    for tile in range(TILES):
        _button(grid, f"map-tile-{tile}", "map-tile", make_tile_handler(tile))
    body.appendChild(grid)
    info = _element("p", "map-info", "comparison-message")
    info.setAttribute("role", "status")
    body.appendChild(info)
    _button(body, "map-line-button", "secondary", on_line)


def _position(tile):
    return f"Row {tile // MAP_SIZE + 1}, column {tile % MAP_SIZE + 1}"


def _units_text(units):
    return ", ".join(f"{units.count(t)} {PLANT_LABEL[t]}" for t in GENERATION_TYPES if t in units)


def tile_label(state, tile):
    terrain = state.map_terrain(tile)
    if terrain == "city":
        return f"{_position(tile)}, the city"
    far = ", far from the city" if state.map_far(tile) else ""
    lined = ", line built" if tile in state.map_lines else ""
    units = state.map_on_tile(tile)
    return f"{_position(tile)}, {terrain}{far}{lined}, {_units_text(units) if units else 'empty'}"


def info_text(state):
    tile = state.map_selected
    if tile < 0 or tile == state.map_city():
        return "No tile picked yet."
    units = state.map_on_tile(tile)
    steps = state.map_steps(tile)
    line = " (line built)" if tile in state.map_lines else " (no line: 80%)" if state.map_far(tile) else ""
    renewables = ", ".join(
        f"{PLANT_LABEL[t].lower()} {round(100 * state.map_factor(t, tile))}%" for t in GENERATION_TYPES if t in RENEWABLE_TYPES)
    beside = " Next to the city: coal or nuclear here costs money every round." if state.map_beside_city(tile) else ""
    here = _units_text(units) if units else "nothing yet"
    return (f"{_position(tile)}: {state.map_terrain(tile)}, {steps} steps from the city{line}. Output here: {renewables}. "
            f"Built here: {here} (room for {MAP_TILE_ROOM - len(units)} more).{beside}")


def status_text(state):
    if not state.map_on:
        if state.campaign_level:
            return "Off. A campaign level has its own fixed start."
        if state.unstarted():
            return "Off. Turn it on before your first build to play this run on the map."
        return "Off for this run. It can be turned on before the first build of a new run."
    change = state.map_delivery_change()
    cost = state.map_pushback_cost()
    installed = state.total_capacity()
    pushback = f" City pushback: {cost} funds a round." if cost else ""
    return f"On. Before weather, your fleet delivers {max(0.0, installed + change):.0f} of {installed:.0f} installed.{pushback}"


def render_map():
    state = runstate.state
    toggle = document.getElementById("map-toggle-button")
    toggle.innerText = f"Map mode: {'on' if state.map_on else 'off'}"
    toggle.disabled = not state.unstarted() or bool(state.campaign_level)
    toggle.setAttribute("aria-pressed", "true" if state.map_on else "false")
    document.getElementById("map-status").innerText = status_text(state)
    grid, info, line = (document.getElementById(i) for i in ("map-grid", "map-info", "map-line-button"))
    grid.hidden = info.hidden = not state.map_on
    tile = state.map_selected
    can_line = state.map_on and tile >= 0 and tile != state.map_city() and state.map_far(tile) and tile not in state.map_lines
    line.hidden = not can_line
    if not state.map_on:
        return
    state.map_sync()
    info.innerText = info_text(state)
    line.innerText = f"Run a line to this tile ({MAP_LINE_COST})"
    line.disabled = state.funds < MAP_LINE_COST
    for i in range(TILES):
        button = document.getElementById(f"map-tile-{i}")
        terrain = state.map_terrain(i)
        units = state.map_on_tile(i)
        button.innerText = MAP_TERRAIN_ICON[terrain] + ("\n" + "".join(PLANT_ICON[u] for u in units) if units else "")
        extra = (" map-tile--far" if state.map_far(i) and i not in state.map_lines and terrain != "city" else "")
        button.className = f"map-tile map-tile--{terrain}{extra}" + (" map-tile--picked" if i == tile else "")
        button.disabled = terrain == "city"
        label = tile_label(state, i)
        button.title = label
        button.setAttribute("aria-label", label)
        button.setAttribute("aria-pressed", "true" if i == tile else "false")
