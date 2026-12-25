"""Made for you: counts that grow. R4-PN-20, smart routes: when one answer waters several plots, the routine that did it is
logged with its best haul. R4-PN-21, a lifetime count of words seen; R4-PN-28,
the course completion bar.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_runstate as runstate
from champ_extras import ui_text
from champ_minigames_core import route_listeners
from champ_mine import ROUTES, STRIP, register_tool, whole
from champ_model import state
from champ_points import practice_listeners
from champ_proficiency import test_listeners
from champ_rules import PRACTICE_MODES, STAGE_AUTOMATED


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
    """Only when the count is ahead of what the rest of the save already shows, so answering alone adds no key."""
    return seen["words"] if seen["words"] > _baseline() else None


def _load_words(raw):
    seen["words"] = whole(raw, 100_000_000)


practice_listeners.append(_saw_practice)
state.on_review_listeners.append(_saw_review)
STRIP.append(_strip_words)
register_tool("words", "Words seen", "👁️", "Collections", _render_words,
              note="Every question answered and every plot reviewed adds to it.", save=_save_words, load=_load_words)


# --- R4-PN-28: course completion ---------------------------------------------

ARCADE_MODES = ("blitz", "sprint", "racer", "boutique", "cafe", "pairs", "gaps", "listenpick", "wordorder")
PASS_PERCENT = 80
passed_weeks = []  # week sequences whose weekly test was passed, changed in place


def _note_test(sequence, correct, total):
    if total and correct * 100 >= total * PASS_PERCENT and sequence not in passed_weeks:
        passed_weeks.append(sequence)


def completion_parts():
    """[(label, done, out of)] for the three things the bar averages."""
    weeks = {plot.sequence for plot in state.plots}
    return [
        ("Plots Automated", sum(1 for p in state.plots if p.stage == STAGE_AUTOMATED), len(state.plots)),
        ("Arcade games tried", sum(1 for m in ARCADE_MODES if runstate.practice_ledger[m]["total"]), len(ARCADE_MODES)),
        (f"Weekly tests passed ({PASS_PERCENT}% or better)", len(weeks.intersection(passed_weeks)), len(weeks)),
    ]


def completion_percent():
    """The average of the three, rounded down, so 100 means all of it."""
    parts = completion_parts()
    return int(100 * sum(done / total for _label, done, total in parts) / len(parts) + 1e-9)


def _bar(body, percent, label):
    bar = ui_text("div", "", "mine-bar")
    bar.setAttribute("role", "progressbar")
    bar.setAttribute("aria-label", label)
    bar.setAttribute("aria-valuemin", "0")
    bar.setAttribute("aria-valuemax", "100")
    bar.setAttribute("aria-valuenow", str(percent))
    fill = ui_text("span", "")
    fill.style.width = f"{percent}%"
    bar.appendChild(fill)
    body.appendChild(bar)


def _render_completion(body):
    percent = completion_percent()
    body.appendChild(ui_text("p", f"{percent}%", "mine-bignumber"))
    _bar(body, percent, "Course completion")
    for label, done, total in completion_parts():
        body.appendChild(ui_text("p", f"{label}: {done} of {total}", "dashboard-practice-row"))


def _save_completion():
    return sorted(passed_weeks) if passed_weeks else None


def _load_completion(raw):
    weeks = {plot.sequence for plot in state.plots}
    passed_weeks[:] = sorted({w for w in raw if type(w) is int and w in weeks}) if isinstance(raw, list) else []


test_listeners.append(_note_test)
register_tool("completion", "Course completion", "📊", "Collections", _render_completion,
              note="One bar for the whole course, and all of it can be reached.", save=_save_completion,
              load=_load_completion, label=lambda: f"📊 Course completion: {completion_percent()}%")
