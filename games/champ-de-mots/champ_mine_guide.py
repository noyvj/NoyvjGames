"""Made for you: R4-PN-24, "Would you like a suggestion?". Nothing is proposed until the button is pressed; then one next
thing to do, with a button that opens it.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_text
from champ_mine import STRIP, show_tool, strip_button
from champ_mine_breaks import rescue_offered
from champ_mine_path import path_run
from champ_mine_routines import marathon_done
from champ_model import is_due, is_wilting, state


suggestion = {"shown": False, "turn": 0}


def suggestions():
    """[(what to say, tool key or None)] that make sense right now, best first. None means the farm itself."""
    planted = [p for p in state.plots if p.last_reviewed is not None]
    wilting = sum(1 for p in planted if is_wilting(p, state.current_day))
    due = sum(1 for p in planted if is_due(p, state.current_day))
    found = []
    if rescue_offered():
        found.append(("Take the welcome-back walk to wake your resting plots.", "rescue"))
    if wilting:
        found.append((f"{wilting} plot{'s are' if wilting != 1 else ' is'} wilting. A few stones of a path quest would "
                      "water some.", "path"))
    if due and not wilting:
        found.append((f"{due} plot{'s are' if due != 1 else ' is'} due: water from the farm itself.", None))
    if not planted:
        found.append(("Your farm is new. Tap a plot in Week 1 to plant your first word.", None))
    if not path_run.done:
        found.append(("A three-minute quest on Path stones.", "path"))
    if not marathon_done():
        found.append(("A longer sit: the warm-up stage of the Marathon plan.", "marathon"))
    found.append(("Something quiet: the Bedtime ten.", "bedtime"))
    found.append(("Something playful: a few gates on the Grammar rule board.", "gates"))
    found.append(("Something social: read Léa's messages.", "penfriend"))
    return found


def ask():
    suggestion["shown"] = True


def another():
    suggestion["turn"] += 1


def dismiss():
    suggestion.update({"shown": False, "turn": 0})


def current_suggestion():
    found = suggestions()
    return found[suggestion["turn"] % len(found)]


def _go(key):
    dismiss()
    if key is not None:
        show_tool(key)


def _strip_suggestion(strip):
    box = ui_text("div", "", "mine-suggest")
    if not suggestion["shown"]:
        strip_button(box, "Would you like a suggestion?", ask, "suggest-ask-button")
    else:
        text, key = current_suggestion()
        line = ui_text("p", text)
        line.id = "suggest-text"
        line.setAttribute("role", "status")
        box.appendChild(line)
        if key is not None:
            strip_button(box, "Open it", lambda: _go(key), "suggest-open-button", "primary")
        strip_button(box, "Another one", another, "suggest-another-button")
        strip_button(box, "No thanks", dismiss, "suggest-close-button")
    strip.appendChild(box)
    return True


STRIP.append(_strip_suggestion)
