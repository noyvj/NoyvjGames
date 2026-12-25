"""R4-PG-8 blackout restore: after an outage that damaged a plant, reconnect the city in a safe order for a small
repair grant. Optional, untimed, nothing is lost by ignoring it or by picking out of order."""

import grid_runstate as runstate
from grid_book import book_add, book_get, recording
from grid_deck import btn, esc, notice, panel, para
from grid_state_features import clean_int, feature_field, round_end_hook

RESTORE_GRANT = 40
# (id, name, why it goes here)
ORDER = (
    ("hospital", "Hospital", "Life support and the operating theatre cannot wait."),
    ("water", "Water works", "Pumps keep taps running and toilets flushing, for the hospital too."),
    ("homes", "Homes", "People need light, heat and a charged phone."),
    ("factory", "Factory", "It restarts last: it draws the most and a late start harms no one."),
)
SHOWN = ("factory", "homes", "hospital", "water")


def _clean_restore(raw):
    if not isinstance(raw, dict) or "step" not in raw:
        return {}
    return {"round": clean_int(0, 10 ** 6)(raw.get("round")), "step": clean_int(0, len(ORDER) - 1)(raw.get("step"))}


feature_field("restore", dict, _clean_restore)
_message = {"text": ""}


@round_end_hook
def open_restore(state, info):
    if info["event"] and info["event"].get("type") == "damage" and not state.restore:
        state.restore = {"round": info["round"], "step": 0}
        if state is runstate.state:
            _message["text"] = ""


def reconnect(state, place):
    """Try to reconnect one place. Returns True when it was the next one."""
    if not state.restore:
        return False
    step = state.restore["step"]
    wanted = ORDER[step]
    if place != wanted[0]:
        name = dict((o[0], o[1]) for o in ORDER).get(place)
        if name:
            _message["text"] = f"Not {name} yet: something that matters more is still dark. Nothing is lost."
        return False
    if step + 1 < len(ORDER):
        state.restore = {"round": state.restore["round"], "step": step + 1}
        _message["text"] = f"{wanted[1]} is back. {wanted[2]}"
        return True
    state.restore = {}
    state.funds += RESTORE_GRANT
    state.lifetime_revenue += RESTORE_GRANT
    _message["text"] = f"Every light is back. The city sends a repair grant of {RESTORE_GRANT} funds."
    if recording(state):
        book_add("count:restores")
    return True


@notice
def restore_notice():
    if runstate.state.restore:
        return (para("A plant was damaged and parts of the city are dark. You can restore them in a safe order.",
                     "callout") + btn("open-panel", "Open the restore sequence", "restore-panel"))
    return ""


def restore_body():
    state = runstate.state
    out = para(f"Outages restored so far: {book_get('count:restores'):.0f}.")
    if _message["text"]:
        out += para(esc(_message["text"]), "callout")
    if not state.restore:
        return out + para("No outage to restore. This opens when a disruption damages a plant.")
    step = state.restore["step"]
    out += para(f"Step {step + 1} of {len(ORDER)}: which place gets power next?")
    done = [o[0] for o in ORDER[:step]]
    for place in SHOWN:
        name = next(o[1] for o in ORDER if o[0] == place)
        out += btn("restore-pick", f"{name} (on)" if place in done else name, place, disabled=place in done) + " "
    return out


panel("restore-panel", "deck-play", "Blackout restore", restore_body,
      actions={"restore-pick": lambda arg, value: reconnect(runstate.state, arg) or True})
