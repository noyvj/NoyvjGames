"""The study timer (L-22): an optional focus timer the player starts. Crops grow in discrete steps while it runs, a
finished session adds a point to the practice score ('Study timer'), and stopping early loses nothing and costs nothing.
The clock itself lives on the minigame side (champ_minigames_clock); this module only reads it. Nothing here ever starts
by itself and nothing is lost by closing the panel: it is a plain study aid, not a race.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_minigames_clock as clock
import champ_runstate as runstate
from champ_extras import register_extra, ui_button, ui_text
from champ_points import record_practice
from champ_util import _element, pref_get, pref_set


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

FOCUS_CLOCK = "focus"
FOCUS_LENGTHS = (15, 25, 45)  # minutes
PREF_FOCUS_MINUTES = "champ-focus-minutes"
CROP_STAGES = (("🌱", "seedlings"), ("🌿", "young plants"), ("🌾", "tall plants"), ("🌽", "ripe crops"))
CROPS_SHOWN = 5
focus_info = {"message": ""}


def focus_minutes():
    value = pref_get(PREF_FOCUS_MINUTES, "25")
    try:
        minutes = int(value)
    except (TypeError, ValueError):
        return 25
    return minutes if minutes in FOCUS_LENGTHS else 25


def set_focus_minutes(minutes):
    if minutes in FOCUS_LENGTHS and not clock.clock_active(FOCUS_CLOCK):
        pref_set(PREF_FOCUS_MINUTES, minutes)


def crop_stage(seconds, total):
    """0 to 3: how far the crops have grown after `seconds` of a `total`-second session (only ever goes up)."""
    if total <= 0:
        return 0
    return max(0, min(len(CROP_STAGES) - 1, int(len(CROP_STAGES) * seconds / total)))


def clock_text(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


def sessions_finished(ledger):
    entry = ledger.get("focus")
    return entry["correct"] if entry else 0


def start_focus():
    focus_info["message"] = ""
    clock.clock_start(FOCUS_CLOCK, focus_minutes() * 60)


def stop_focus():
    seconds = clock.clock_stop(FOCUS_CLOCK)
    minutes = seconds // 60
    focus_info["message"] = (
        f"Stopped after {minutes} minute{'s' if minutes != 1 else ''}. Nothing is lost: stopping costs no points and "
        "no progress, and you can start again whenever you like."
    )


def finish_focus():
    record_practice("focus", True)
    focus_info["message"] = (
        f"Session finished: {focus_minutes()} minutes of study. One point added to your practice score."
    )


def _lines():
    total = focus_minutes() * 60
    seconds = clock.clock_seconds(FOCUS_CLOCK)
    stage = crop_stage(seconds, total)
    glyph, word = CROP_STAGES[stage]
    remaining = clock.clock_remaining(FOCUS_CLOCK)
    return (
        f"Time left: {clock_text(remaining if remaining is not None else total)}",
        " ".join([glyph] * CROPS_SHOWN),
        f"Your crops: {word}.",
    )


def _on_tick(finished):
    import champ_extras  # noqa: PLC0415 -- only to ask whether the panel is open

    if finished:
        finish_focus()
        render()
        return
    if "focus" not in champ_extras.OPEN:
        return
    time_line, crops, crops_word = _lines()
    try:
        _element("focus-time-line").innerText = time_line
        _element("focus-crops-line").innerText = crops
        _element("focus-crops-word").innerText = crops_word
    except (KeyError, AttributeError):  # the fake page raises, a real page gives None
        pass


clock.clock_listen(FOCUS_CLOCK, _on_tick)


def _render_body(body):
    running = clock.clock_active(FOCUS_CLOCK)
    body.appendChild(ui_text(
        "p",
        "An optional study timer. Pick a length, start it and work on whatever you like: your crops grow while it runs "
        "and a finished session adds a point to your practice score. Stop whenever you want: nothing is lost.",
        "practice-note",
    ))
    if running:
        time_line, crops, crops_word = _lines()
        for element_id, text, cls in (
            ("focus-time-line", time_line, "status-line"),
            ("focus-crops-line", crops, "focus-crops"),
            ("focus-crops-word", crops_word, "practice-note"),
        ):
            line = ui_text("p", text, cls)
            line.id = element_id
            line.setAttribute("aria-live", "off")
            body.appendChild(line)
        body.appendChild(ui_button("Stop (nothing is lost)", stop_focus, "focus-stop-button"))
    else:
        group = ui_text("div", "", "focus-lengths")
        group.setAttribute("role", "group")
        group.setAttribute("aria-label", "Session length")
        chosen = focus_minutes()
        for minutes in FOCUS_LENGTHS:
            def pick(m=minutes):
                set_focus_minutes(m)
            button = ui_button(f"{minutes} min", pick, f"focus-length-{minutes}-button")
            button.setAttribute("aria-pressed", "true" if minutes == chosen else "false")
            group.appendChild(button)
        body.appendChild(group)
        body.appendChild(ui_button(f"Start {chosen} minutes", start_focus, "focus-start-button", "primary"))
        if focus_info["message"]:
            message = ui_text("p", focus_info["message"], "status-line")
            message.id = "focus-message"
            body.appendChild(message)
    body.appendChild(ui_text(
        "p", f"Study timer sessions finished: {sessions_finished(runstate.practice_ledger)}.", "practice-note",
    ))


register_extra("focus", "Study timer", "⏱️", _render_body)
