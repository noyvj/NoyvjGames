"""R4-PG-17: the Fault tracing panel, its notice and the collection of named causes. The rules are in grid_fault.py."""

import grid_runstate as runstate
from grid_book import book_add, book_count, book_get, book_put, book_set
from grid_deck import btn, notice, panel, para
from grid_fault import (
    CAUSE, CAUSES, FIRST_BONUS, FLICKER_EVERY, INSTRUMENTS, LATER_BONUS, READINGS, flicker_cause, name_flicker,
    open_flicker, practice_cause, wrong_names,
)

_checked = {}  # (case, key) -> instruments looked at; this visit only
_practice = {"on": False, "wrong": []}
_said = {"text": ""}


def _case():
    """(kind, key, cause id, wrong names so far) for the flicker being traced, or None."""
    state = runstate.state
    if _practice["on"]:
        number = int(book_get("fault:practice"))
        return "practice", number, practice_cause(number), _practice["wrong"]
    flicker = open_flicker(state)
    if not flicker:
        return None
    return "real", (state.seed, flicker), flicker_cause(state, flicker), wrong_names(state, flicker)


@notice
def flicker_notice():
    flicker = open_flicker(runstate.state)
    if not flicker or book_get("fault:quiet"):
        return ""
    return para(f"The lights flickered in round {flicker}. " + btn("open-panel", "Trace the fault", "fault-panel"),
                "callout")


def _title():
    return f"Fault tracing ({book_count('fault:cause:')} of {len(CAUSES)} causes, {int(book_get('fault:traced'))} traced)"


def fault_body():
    quiet = bool(book_get("fault:quiet"))
    out = para(f"Every {FLICKER_EVERY} rounds the lights flicker. Check the three instruments and name the cause: "
               f"{FIRST_BONUS} funds for the first name right, {LATER_BONUS} after a miss. No timer, and a flicker you "
               "leave alone does no harm.")
    out += btn("fault-quiet", "Flicker notices: off" if quiet else "Flicker notices: on", pressed=not quiet)
    out += btn("fault-practice", "Stop practising" if _practice["on"] else "Practise on a made-up flicker",
               pressed=_practice["on"])
    if _said["text"]:
        out += para(_said["text"], "status-line")
    case = _case()
    if case is None:
        out += para("No flicker waiting.")
    else:
        kind, key, cause_id, wrong = case
        seen = _checked.setdefault((kind, key), set())
        out += para("A practice flicker (no funds, counts in your collection):" if kind == "practice"
                    else "The flicker on your grid:")
        readings = dict(zip((i for i, _n in INSTRUMENTS), CAUSE[cause_id][2:5]))
        for instrument, name in INSTRUMENTS:
            shown = instrument in seen
            text = f" {READINGS[instrument][readings[instrument]]}" if shown else ""
            out += f'<div class="deck-row">{btn("fault-check", name, instrument, pressed=shown)}{text}</div>'
        if len(seen) == len(INSTRUMENTS):
            out += para("What caused it?")
            out += "".join(btn("fault-name", row[1], row[0], disabled=row[0] in wrong) for row in CAUSES)
        else:
            out += para(f"Check all three instruments ({len(seen)} of {len(INSTRUMENTS)}), then name the cause.")
    named = [row for row in CAUSES if book_get(f"fault:cause:{row[0]}")]
    out += "<h4>Causes you have named</h4>"
    if named:
        out += "<ul>" + "".join(
            f"<li><strong>{row[1]}</strong>: {READINGS['volt'][row[2]]} {READINGS['freq'][row[3]]} "
            f"{READINGS['heat'][row[4]]} {row[5]}</li>" for row in named) + "</ul>"
    else:
        out += para("None yet.")
    return out + para('The readings are a simplified game version. A real grid\'s frequency does fall when load outruns '
                      'generation and rise when generation outruns load (<a href="https://en.wikipedia.org/wiki/'
                      'Utility_frequency" target="_blank" rel="noopener">Wikipedia, Utility frequency</a>).')


def _check(arg, value):
    case = _case()
    if case and arg in READINGS:
        _checked.setdefault((case[0], case[1]), set()).add(arg)
    return False


def _name(arg, value):
    case = _case()
    if not case or arg not in CAUSE:
        return False
    kind, _key, cause_id, _wrong = case
    if kind == "practice":
        right, bonus = arg == cause_id, 0
        if not right:
            _practice["wrong"] = _practice["wrong"] + [arg]
    else:
        right, bonus = name_flicker(runstate.state, arg)
    if not right:
        _said["text"] = "Not that one. Read the three instruments again."
        return kind == "real"
    book_set(f"fault:cause:{cause_id}", 1)
    book_add("fault:traced")
    if kind == "practice":
        book_add("fault:practice")
        _practice["on"], _practice["wrong"] = False, []
    reward = f" +{bonus} funds." if bonus else ""
    _said["text"] = f"Traced: {CAUSE[cause_id][1].lower()}. {CAUSE[cause_id][5]}{reward}"
    return kind == "real"


def _toggle_practice(arg, value):
    _practice["on"], _practice["wrong"], _said["text"] = not _practice["on"], [], ""
    return False


def _toggle_quiet(arg, value):
    book_put("fault:quiet", None if book_get("fault:quiet") else 1)
    return False


panel("fault-panel", "deck-play", "Fault tracing", fault_body, summary=_title,
      actions={"fault-check": _check, "fault-name": _name, "fault-practice": _toggle_practice,
               "fault-quiet": _toggle_quiet})
