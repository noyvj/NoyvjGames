"""Night freight (R4-PE-4): a calm, dim map that follows one ship at a time. Nothing in it needs a click and it changes
no number in the game; it only reads where the ships are."""

from js import document

import trade_runstate as runstate
from trade_album_data import SHIP_MINDS
from trade_colony import active_colony_ids
from trade_keepsakes import album
from trade_mapdraw import NODE_POSITIONS, colony_map_label, route_edges, ship_view_position
from trade_rules import ALL_COLONIES, GOOD_LABEL
from trade_ships import ships
from trade_uikit import _effects_on, _html_escape

_seen = {"ship": None, "at": None}  # where the dot was drawn last, so it can glide from there


def _flying():
    return [ship for ship in ships.values() if ship.purchased and ship.in_transit]


def _next_flying(after_id):
    flying = _flying()
    later = [s for s in flying if after_id is None or s.id > after_id]
    pick = (later or flying)
    return pick[0].id if pick else after_id


def _followed():
    ship = ships.get(runstate.night_ship)
    if ship is None or not ship.in_transit:
        runstate.night_ship = _next_flying(runstate.night_ship)
        ship = ships.get(runstate.night_ship)
    return ship


def night_caption(ship):
    if ship is None or not ship.in_transit:
        return "Every ship is docked. The lanes are quiet."
    start, end = ALL_COLONIES[ship.origin]["name"], ALL_COLONIES[ship.destination]["name"]
    mind = album["aboard"].get(ship.id)
    aboard = f" {SHIP_MINDS[mind[0]][0]} has the helm." if mind else ""
    if ship.cargo_good is None:
        return f"{ship.name} is flying empty from {start} to {end}.{aboard}"
    return f"{ship.name} is carrying {ship.cargo_qty} {GOOD_LABEL[ship.cargo_good]} from {start} to {end}.{aboard}"


def _view_box(active):
    """Frames the colonies in reach, so the map is as large as it can be."""
    xs, ys = [NODE_POSITIONS[c][0] for c in active], [NODE_POSITIONS[c][1] for c in active]
    return f"{min(xs) - 45} {min(ys) - 30} {max(xs) - min(xs) + 90} {max(ys) - min(ys) + 70}"


def _svg(ship):
    active = active_colony_ids()
    lanes = "".join(
        '<line class="night-lane" x1="{}" y1="{}" x2="{}" y2="{}"/>'.format(*NODE_POSITIONS[a], *NODE_POSITIONS[b])
        for a, b in route_edges()
    )
    trail = ""
    if ship is not None and ship.in_transit:
        trail = '<line class="night-trail" x1="{}" y1="{}" x2="{}" y2="{}"/>'.format(
            *NODE_POSITIONS[ship.origin], *NODE_POSITIONS[ship.destination])
    colonies = "".join(
        f'<circle class="night-colony" cx="{NODE_POSITIONS[c][0]}" cy="{NODE_POSITIONS[c][1]}" r="7"/>'
        f'<text class="night-label" x="{NODE_POSITIONS[c][0]}" y="{NODE_POSITIONS[c][1] + 22}">'
        f"{_html_escape(colony_map_label(c))}</text>"
        for c in active
    )
    dot = ""
    if ship is not None:
        x, y = ship_view_position(ship, NODE_POSITIONS)
        glide = ""
        if _effects_on() and _seen["ship"] == ship.id and _seen["at"] is not None and _seen["at"] != (x, y):
            old_x, old_y = _seen["at"]
            glide = f' night-ship--glide" style="--nx: {old_x - x:.1f}px; --ny: {old_y - y:.1f}px'
        _seen["ship"], _seen["at"] = ship.id, (x, y)
        dot = (f'<g class="night-ship{glide}"><circle class="night-glow" cx="{x:.1f}" cy="{y:.1f}" r="15"/>'
               f'<circle class="night-dot" cx="{x:.1f}" cy="{y:.1f}" r="4"/></g>')
    return (f'<svg class="night-map" viewBox="{_view_box(active)}" aria-hidden="true">'
            f"{lanes}{trail}{colonies}{dot}</svg>")


def render_night():
    panel = document.getElementById("night-panel")
    toggle = document.getElementById("night-toggle-button")
    if panel is None or toggle is None:
        return
    panel.hidden = not runstate.night_open
    toggle.setAttribute("aria-expanded", "true" if runstate.night_open else "false")
    if not runstate.night_open:
        return
    ship = _followed()
    caption = document.getElementById("night-caption")
    text = night_caption(ship)
    if caption.innerText != text:  # a screen reader hears each voyage once, not every second
        caption.innerText = text
    document.getElementById("night-view").innerHTML = _svg(ship)
    document.getElementById("night-next-button").disabled = len(_flying()) < 2


def on_toggle_night(event=None):
    runstate.night_open = not runstate.night_open
    _seen["ship"] = None
    render_night()


def on_night_next(event=None):
    runstate.night_ship = _next_flying(runstate.night_ship)
    render_night()
