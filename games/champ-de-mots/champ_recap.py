"""The weekly recap card (L-21): once a real week has finished, a card with the week's waterings, best run of correct answers,
newly automated plots and its hardest word, plus a picture to save or share. The toggle button only says the recap is
ready (nothing pops up); opening it marks it seen, and a quiet week has nothing to show. The tallies live in
champ_calendar (week_stats); this module only reads and draws them. Never scores, never schedules, never nags.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import json

from champ_calendar import week_stats
from champ_extras import register_extra, ui_button, ui_text
from champ_model import state
from champ_phrasebook import phrasebook_entry_text


def recap_summary():
    """(summary dict, 'Last week' or 'This week so far', is_new) for the card, or None when there is nothing to show."""
    prev = week_stats["prev"]
    if prev is not None:
        return prev, "Last week", prev["week"] != week_stats["seen"]
    if week_stats["week"] >= 0 and (week_stats["watered"] or week_stats["best_combo"] or week_stats["misses"]):
        misses = week_stats["misses"]
        hardest = max(sorted(misses), key=lambda pid: misses[pid]) if misses else ""
        return {
            "week": week_stats["week"], "watered": week_stats["watered"], "best_combo": week_stats["best_combo"],
            "new_auto": week_stats["new_auto"], "hardest": hardest, "hardest_misses": misses.get(hardest, 0),
        }, "This week so far", False
    return None


def recap_lines(summary):
    lines = [
        f"Plots watered: {summary['watered']}",
        f"Best run of correct answers: {summary['best_combo']}",
        f"New plots automated: {summary['new_auto']}",
    ]
    plot = state.plots_by_id.get(summary["hardest"])
    if plot is None:
        lines.append("Hardest word: none, nothing gave you trouble.")
    else:
        misses = summary["hardest_misses"]
        lines.append(f"Hardest word: {phrasebook_entry_text(plot)} (missed {misses} time{'s' if misses != 1 else ''}; a sticker may help).")
    return lines


def recap_ready():
    found = recap_summary()
    return found is not None and found[2]


def _toggle_label():
    return "🗓️ Weekly recap (ready)" if recap_ready() else "🗓️ Weekly recap"


def _mark_seen():
    prev = week_stats["prev"]
    if prev is not None:
        week_stats["seen"] = prev["week"]


def save_picture(event=None):
    """Hands the card to the page, which draws it as a PNG and downloads it. False without a page."""
    found = recap_summary()
    if found is None:
        return False
    summary, title, _new = found
    payload = json.dumps(recap_lines(summary))
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return False
    hook = getattr(window, "championRecapImage", None)
    if hook is None:
        return False
    hook(f"Le Champ de Mots: {title.lower()}", payload)
    return True


def _render_body(body):
    found = recap_summary()
    if found is None:
        body.appendChild(ui_text(
            "p", "Nothing to show yet. Once you have studied for a while, a card with the week's waterings, best run, "
            "newly automated plots and hardest word appears here after the week ends. A quiet week is fine.", "row-blurb"))
        return
    summary, title, _new = found
    body.appendChild(ui_text("h3", title, "recap-title"))
    for line in recap_lines(summary):
        body.appendChild(ui_text("p", line, "dashboard-practice-row"))
    body.appendChild(ui_button("Save as a picture", save_picture, "recap-picture-button"))
    body.appendChild(ui_text("p", "This card is for you: close it whenever you like, nothing is expected.", "practice-note"))


register_extra("recap", "Weekly recap", "🗓️", _render_body, on_open=_mark_seen, toggle_label=_toggle_label)
