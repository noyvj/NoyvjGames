"""Made for you: counts that grow. R4-PN-20, smart routes: when one answer waters several plots, the routine that did it is
logged with its best haul.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_text
from champ_minigames_core import route_listeners
from champ_mine import ROUTES, STRIP, register_tool, whole
from champ_rules import PRACTICE_MODES


routes = {"found": {}, "new": ""}  # found: mode -> [best plots at once, times]; "new" is for this session only


def log_route(mode, count):
    if mode not in PRACTICE_MODES:
        return
    best, times = routes["found"].get(mode, (0, 0))
    routes["found"][mode] = [max(best, count), times + 1]
    if count > best:
        routes["new"] = f"Smart route found: {PRACTICE_MODES[mode]}, {count} plots with one answer."


def _strip_route(strip):
    if not routes["new"]:
        return False
    line = ui_text("p", f"⚡ {routes['new']}", "mine-route")
    line.id = "mine-route"
    line.setAttribute("role", "status")
    strip.appendChild(line)
    return True


def _render_routes(body):
    body.appendChild(ui_text("p", f"Smart routes logged: {len(routes['found'])}.", "status-line"))
    if not routes["found"]:
        body.appendChild(ui_text("p", "None yet. A route appears when a single answer waters two or more plots, for "
                                 "example in Boutique Dash, Café Rush or the Verb compiler.", "row-blurb"))
    for mode, (best, times) in routes["found"].items():
        body.appendChild(ui_text("p", f"⚡ {PRACTICE_MODES[mode]}: best {best} plots at once, used {times} "
                                 f"time{'s' if times != 1 else ''}.", "dashboard-practice-row"))


def _save_routes():
    return {mode: list(value) for mode, value in routes["found"].items()} if routes["found"] else None


def _load_routes(raw):
    routes["new"] = ""
    routes["found"] = {
        mode: [whole(value[0]), whole(value[1])]
        for mode, value in (raw.items() if isinstance(raw, dict) else ())
        if mode in PRACTICE_MODES and isinstance(value, list) and len(value) == 2
    }


ROUTES.append(log_route)
route_listeners.append(log_route)
STRIP.append(_strip_route)
register_tool("routes", "Smart routes", "⚡", "Collections", _render_routes,
              note="The clever routines you have found: answers that water more than one plot.",
              save=_save_routes, load=_load_routes)
