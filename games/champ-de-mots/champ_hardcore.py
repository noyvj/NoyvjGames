"""Hardcore mode (L-25): an opt-in challenge. While it is on, the farm asks typed answers wherever a plot has a typed form (no
multiple-choice fallback), accents always count, and the hint cards before an answer (the stubborn-plot re-teach card, the
grammar deep-dive) and the 'that was a slip' undo are switched off. Answering every plot of one week correctly in the
practice panel or the Review tab with it on earns an achievement. Switch it off any time: a plot is never demoted,
nothing is lost, and the progress toward the week stays. The mode is a per-device setting (localStorage); the plots
answered under it are saved (key hardcore_done, only once there is one).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_runstate as runstate
from champ_achievements import hardcore_done, hardcore_week_progress
from champ_extras import register_extra, ui_button, ui_text
from champ_util import pref_get, pref_set
from champ_watering import water_listeners


PREF_HARDCORE = "champ-hardcore"
HARDCORE_RULES = (
    "Typed answers wherever a plot has a typed form: no multiple-choice fallback.",
    "Accents always count, whatever the accent setting says.",
    "No hints before you answer: the stubborn-plot re-teach card and the grammar deep-dive are hidden.",
    "No 'that was a slip' undo.",
    "Answer every plot of one week correctly, in the practice panel or the Review tab, to earn \"A week under Hardcore\".",
)


def load_hardcore_pref():
    runstate.HARDCORE = pref_get(PREF_HARDCORE, "0") == "1"


def set_hardcore(on):
    runstate.HARDCORE = bool(on)
    pref_set(PREF_HARDCORE, "1" if on else "0")


def note_hardcore_correct(plot, kind):
    """A correct answer in the practice panel or the Review tab while Hardcore is on counts that plot toward its week."""
    if runstate.HARDCORE and (runstate.practice_open or runstate.review_mode is not None):
        hardcore_done.add(plot.plot_id)


water_listeners.append(note_hardcore_correct)


def hardcore_done_state():
    return sorted(hardcore_done)


def _render_body(body):
    on = runstate.HARDCORE
    body.appendChild(ui_text(
        "p", "An optional challenge for when the farm feels easy. It is entirely your choice, and you can switch it off at "
        "any moment: nothing is lost and no plot ever goes backwards.", "practice-note"))
    for rule in HARDCORE_RULES:
        body.appendChild(ui_text("p", f"• {rule}", "dashboard-practice-row"))
    toggle = ui_button(f"Hardcore mode: {'on' if on else 'off'} (press to switch)", lambda: set_hardcore(not on),
                       "hardcore-switch-button")
    toggle.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(toggle)
    done, total = hardcore_week_progress()
    body.appendChild(ui_text("p", f"Closest week so far: {done} of {total} plots answered under Hardcore.", "practice-note"))


register_extra(
    "hardcore", "Hardcore mode", "🌶️", _render_body,
    growth_note="Plot growth is unchanged: waterings under Hardcore grow plots exactly as they always do.",
)
