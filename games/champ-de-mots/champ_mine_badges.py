"""Made for you: counts that grow. R4-PN-20, smart routes: when one answer waters several plots, the routine that did it is
logged with its best haul. R4-PN-21, a lifetime count of words seen.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_runstate as runstate
from champ_extras import ui_text
from champ_minigames_core import route_listeners
from champ_mine import ROUTES, STRIP, register_tool, whole
from champ_model import state
from champ_points import practice_listeners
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


# --- R4-PN-21: words seen ----------------------------------------------------

seen = {"words": 0}


def _baseline():
    """What the save already shows: every answered practice question and every planted plot."""
    return (sum(entry["total"] for entry in runstate.practice_ledger.values())
            + sum(1 for plot in state.plots if plot.last_reviewed is not None))


def words_seen():
    return max(seen["words"], _baseline())


def _add_words(count):
    seen["words"] = min(max(seen["words"] + count, _baseline()), 100_000_000)


def _saw_practice(mode, correct):
    _add_words(1)


def _saw_review(plot_id, correct):
    plot = state.plots_by_id[plot_id]
    text = plot.label if plot.is_grammar_rule else plot.items[0].get("fr", plot.label)
    _add_words(max(1, len(text.split())))


def _strip_words(strip):
    total = words_seen()
    if not total:
        return False
    line = ui_text("p", f"👁️ Words seen: {total:,}", "mine-words")
    line.id = "mine-words"
    strip.appendChild(line)
    return True


def _render_words(body):
    total = words_seen()
    body.appendChild(ui_text("p", f"{total:,}", "mine-bignumber"))
    body.appendChild(ui_text("p", "words have passed your eyes. It only ever goes up.", "row-blurb"))
    step = 100 if total < 1000 else 1000
    body.appendChild(ui_text("p", f"Next round number: {(total // step + 1) * step:,}.", "status-line"))


def _save_words():
    return words_seen() if seen["words"] else None


def _load_words(raw):
    seen["words"] = whole(raw, 100_000_000)


practice_listeners.append(_saw_practice)
state.on_review_listeners.append(_saw_review)
STRIP.append(_strip_words)
register_tool("words", "Words seen", "👁️", "Collections", _render_words,
              note="Every question answered and every plot reviewed adds to it.", save=_save_words, load=_load_words)
