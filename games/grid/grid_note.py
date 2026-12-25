"""R4-GR-15: a one-line note to yourself, written in one round and shown at the start of the next."""

import grid_runstate as runstate
from grid_deck import btn, esc, notice, panel, para
from grid_state_features import clean_int, feature_field

NOTE_MAX = 120
_typed = {"text": ""}  # what is in the box right now (never saved)


def _clean_note(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("text"), str) or not raw["text"].strip():
        return {}
    return {"text": raw["text"].strip()[:NOTE_MAX], "round": clean_int(1, 10 ** 6)(raw.get("round"))}


feature_field("note_self", dict, _clean_note)


@notice
def note_notice():
    note = runstate.state.note_self
    if note and runstate.state.round_number == note["round"] + 1:
        return para(f"Your note from round {note['round']}: {esc(note['text'])}", "callout")
    return ""


def note_body():
    note = runstate.state.note_self
    if not note:
        return para("No note yet. What did you want to remember next round?")
    return para(f"Last note (round {note['round']}): {esc(note['text'])}", "status-line")


def _type(arg, value):
    _typed["text"] = value


def _keep(arg, value):
    state = runstate.state
    text = (value or _typed["text"]).strip()
    state.note_self = _clean_note({"text": text, "round": state.round_number}) if text else {}


panel("note-panel", "deck-goals", "Note to self", note_body,
      static=('<input type="text" data-field="note" data-enter="note-keep" maxlength="120" '
              'aria-label="Note to yourself for next round" placeholder="One line for next round">'
              '<button type="button" class="secondary" data-action="note-keep">Keep note</button>'),
      actions={"field:note": _type, "note-keep": _keep})
