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
from champ_points import STUDY_BUDDY_SECONDS_PER_REVIEW, record_practice, study_buddy_overdue_count
from champ_reportlog import _record_report_log_entry
from champ_rules import STAGE_SEED
from champ_reports import _dispatch_report
from champ_phrasebook import in_phrasebook, toggle_phrasebook
from champ_mnemonic import get_sticker, set_sticker
from champ_planner import exam_days_left
from champ_watering import WATER_FULL, water_today_text, _water_today_tally
from champ_practice import answer_listeners, open_practice, session_hooks
from champ_practice_base import close_practice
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


# --- the Five-minute set (phone): as many due words as fit in five minutes, then a summary --------------------------
FIVE_MINUTE_WORDS = 5 * 60 // STUDY_BUDDY_SECONDS_PER_REVIEW
five_set = {"queue": [], "index": 0, "right": {}, "watered": 0, "active": False, "done": False}  # changed in place


def five_minute_plots():
    """Due reviews first (longest overdue first), topped up with new plots in course order."""
    due = sorted(
        (p for p in state.due_plots() if p.last_reviewed is not None), key=lambda p: p.next_due or 0
    )[:FIVE_MINUTE_WORDS]
    fresh = [p for p in state.due_plots() if p.last_reviewed is None]
    return due + fresh[:FIVE_MINUTE_WORDS - len(due)]


def _five_current():
    """The plot id the set is on, or None when the set is over or has been left."""
    if not five_set["active"]:
        return None
    plot_id = five_set["queue"][five_set["index"]]
    question = runstate.current_question
    if not runstate.practice_open or question is None or question["plot_id"] != plot_id:
        five_set["active"] = False  # closed, or another plot was opened: the set is left, nothing is lost
        return None
    return plot_id


def _five_answered(plot_id, correct):
    if _five_current() != plot_id:
        return
    five_set["right"][plot_id] = bool(correct)
    if correct and runstate.current_water_kind == WATER_FULL:
        five_set["watered"] += 1
    record_practice("fiveminute", bool(correct), count_study=False)


def _five_next():
    if _five_current() is None:
        return False
    five_set["index"] += 1
    if five_set["index"] >= len(five_set["queue"]):
        five_set.update(active=False, done=True)
        close_practice()
    else:
        open_practice(five_set["queue"][five_set["index"]])
    return True


def desk_five_start():
    plots = five_minute_plots()
    five_set.update(queue=[p.plot_id for p in plots], index=0, right={}, watered=0, active=bool(plots), done=False)
    if plots:
        open_practice(five_set["queue"][0])
    return len(plots)


def desk_five_state():
    _five_current()
    return json.dumps({
        "active": five_set["active"], "done": five_set["done"], "at": five_set["index"] + 1,
        "total": len(five_set["queue"]), "answered": len(five_set["right"]),
        "right": sum(five_set["right"].values()), "watered": five_set["watered"],
    })


def desk_five_dismiss():
    five_set.update(done=False, active=False)


answer_listeners.append(_five_answered)
session_hooks["next"] = _five_next


def desk_ledger():
    """{practice mode: [right, answered]} for the phone's game lobby."""
    return json.dumps({
        mode: [entry["correct"], entry["total"]] for mode, entry in runstate.practice_ledger.items()
    })


# --- the offline set (phone): next week's words kept on the device --------------------------------------------------
def desk_weeks():
    """Every week as {seq, label}, and the week after the furthest one that has been watered."""
    weeks = {}
    reached = 0
    for plot in state.plots:
        weeks.setdefault(plot.sequence, f"{plot.course} wk {plot.week} · {plot.topic_title}")
        if plot.last_reviewed is not None:
            reached = max(reached, plot.sequence)
    later = [seq for seq in sorted(weeks) if seq > reached]
    return json.dumps({
        "weeks": [{"seq": seq, "label": weeks[seq]} for seq in sorted(weeks)],
        "next": later[0] if later else max(weeks),
    })


def desk_week_words(seq):
    """The French and English pairs of one week, without repeats."""
    words = {}
    label = ""
    for plot in state.plots:
        if plot.sequence != int(seq):
            continue
        label = label or f"{plot.course} wk {plot.week} · {plot.topic_title}"
        if plot.topic_type == "grammar":
            pairs = [(item.get("fr"), item.get("en")) for item in plot.items]
        else:
            pairs = [plot_meaning(plot)]
        for fr, en in pairs:
            if fr and en:
                words.setdefault(str(fr), str(en))
    return json.dumps({"seq": int(seq), "label": label, "words": [{"fr": fr, "en": en} for fr, en in words.items()]})


def desk_offline_results(right, total):
    """Answers given on the offline set, possibly without the farm loaded, counted now."""
    total = max(0, min(int(total), 500))
    right = max(0, min(int(right), total))
    for number in range(total):
        record_practice("offlineset", number < right)
    render()
