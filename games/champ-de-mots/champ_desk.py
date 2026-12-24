"""Data and actions for the page's own scripts (the Desktop tools in pc-*.js and the phone tools in mo-*.js): the plot
list, one plot's hover card, adding a note, flagging a mistake and the day's study numbers. Every function returns a
JSON string or a plain value, so JavaScript never reads a Python variable by name.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import json

import champ_runstate as runstate
from champ_catalog import CULTURAL_NOTES_BY_SEQUENCE
from champ_labels import REPORT_GAME_ID, STAGE_ICON, STAGE_LABEL
from champ_model import answer_log, is_due, is_wilting, state
from champ_points import study_buddy_overdue_count
from champ_reportlog import _record_report_log_entry
from champ_rules import STAGE_SEED
from champ_reports import _dispatch_report
from champ_phrasebook import in_phrasebook, toggle_phrasebook
from champ_mnemonic import get_sticker, set_sticker
from champ_planner import exam_days_left
from champ_watering import water_today_text, _water_today_tally
from champ_practice import open_practice
from champ_renderer import render

FLAG_MARKER = "[flagged as a mistake from the farm]"
flagged = set()  # plot ids already flagged this visit; changed in place only


def plot_meaning(plot):
    """(word, meaning) as one plot shows them: a grammar plot is its title and rule."""
    if plot.topic_type == "grammar":
        return str(plot.label), str(plot.rule or "")
    item = plot.items[0]
    return str(item.get("fr") or plot.label), str(item.get("en") or "")


def next_review_text(plot):
    if plot.next_due is None:
        return "Not planted yet"
    wait = plot.next_due - state.current_day
    if wait <= 0:
        return f"Due now (day {state.current_day + 1})"
    return f"Day {plot.next_due + 1}, in {wait} day{'s' if wait != 1 else ''}"


def _plot_row(plot):
    word, meaning = plot_meaning(plot)
    search = [word, meaning, plot.topic_title]
    if plot.topic_type == "grammar":
        search += [str(item.get(key, "")) for item in plot.items for key in ("fr", "en")]
    return {
        "id": plot.plot_id, "fr": word, "en": meaning, "topic": plot.topic_title, "type": plot.topic_type,
        "seq": plot.sequence, "stage": plot.stage, "due": is_due(plot, state.current_day),
        "wilting": is_wilting(plot, state.current_day), "weeds": plot.in_weeds,
        "phrasebook": in_phrasebook(plot.plot_id), "search": " ".join(search),
    }


def desk_plot_index():
    """Every plot, for the search windows and the word list."""
    return json.dumps([_plot_row(plot) for plot in state.plots])


def desk_plot_card(plot_id):
    """One plot's facts for the hover card, the detail pane and the right-click menu; "null" if unknown."""
    plot = state.plots_by_id.get(str(plot_id))
    if plot is None:
        return "null"
    word, meaning = plot_meaning(plot)
    card = _plot_row(plot)
    del card["search"]
    card.update({
        "word": word, "meaning": meaning, "icon": STAGE_ICON[plot.stage],
        "stage_label": STAGE_LABEL[plot.stage].split(" — ")[0], "week": f"Week {plot.sequence}",
        "next_review": next_review_text(plot),
        "history": [mark == "1" for mark in answer_log.get(plot.plot_id, "")],
        "culture": CULTURAL_NOTES_BY_SEQUENCE.get(plot.sequence, ""),
        "note": get_sticker(plot.plot_id), "flagged": plot.plot_id in flagged,
    })
    return json.dumps(card)


def desk_water(plot_id):
    """Open the watering question for one plot."""
    return open_practice(str(plot_id)) is not None


def desk_set_note(plot_id, text):
    """The player's own note on a plot: the same memory sticker a missed answer shows."""
    saved = set_sticker(str(plot_id), str(text))
    render()
    return saved


def desk_flag(plot_id):
    """Send the plot's French to the same answer-report queue as the other report buttons, once per visit."""
    plot = state.plots_by_id.get(str(plot_id))
    if plot is None or plot.plot_id in flagged:
        return False
    flagged.add(plot.plot_id)
    word, _meaning = plot_meaning(plot)
    payload = {
        "game_id": REPORT_GAME_ID, "item_id": plot.plot_id, "submitted_answer": FLAG_MARKER,
        "marked_correct_answer": [word], "topic_type": plot.topic_type,
    }
    _dispatch_report(payload)
    _record_report_log_entry(payload)
    render()
    return True


def desk_toggle_phrasebook(plot_id):
    saved = toggle_phrasebook(str(plot_id))
    render()
    return saved


def desk_summary():
    """Today's study numbers: reviews due, what has been watered, words known and the exam countdown."""
    days = exam_days_left()
    return json.dumps({
        "day": state.current_day + 1,
        "due": study_buddy_overdue_count(),  # already planted and ready again
        "new": sum(1 for p in state.plots if p.last_reviewed is None),
        "watered": len(_water_today_tally()["watered"]),
        "watered_text": water_today_text(),
        "known": sum(1 for p in state.plots if p.stage != STAGE_SEED),
        "total": len(state.plots),
        "exam_date": runstate.exam_date or "",
        "exam_days": days,
    })
