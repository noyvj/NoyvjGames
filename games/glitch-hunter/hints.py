"""Glitch Hunter -- the hint ladder. Each rung is asked for: a nudge (which rule is weakest), a hint (two squares that matter) and the
answer (the moves). A hint is about the first glitch in the room that is not logged yet."""

import quirks
import rooms
import rules

# flag -> what the second rung says
LOOK = {
    "samestep_push": "Ask a box to go somewhere it cannot.",
    "samestep_gate": "Leave the plate and use the gate in the same step.",
    "samestep_hand": "Change what you hold just before you touch the door.",
    "offby_east": "Walk along the east edge. Count the columns.",
    "offby_south": "Walk along the bottom edge. Count the rows.",
    "offby_toll": "Try the toll gate one coin short.",
    "wrap_meter": "Spend money you do not have.",
    "wrap_edge": "Find a gap in the outer wall and keep going.",
    "double_coin": "Watch the meter closely when you pick up a coin.",
    "double_belt": "Watch where a belt puts things, not where it points.",
    "double_push": "Push once and count the squares.",
    "stale_box": "Push the same box twice running.",
    "stale_plate": "Take the weight off a plate, then use the gate at once.",
    "sticky_door": "Open a door and look at your hands.",
    "sticky_drop": "Put something down and look at your hands.",
    "sticky_swap": "Try to put a thing down where one already lies.",
}
LABELS = ("Would you like a suggestion?", "Show me two squares", "Show me the answer", "That is every hint here")
WORDS = {"U": "up", "D": "down", "L": "left", "R": "right", "G": "grab"}


def words(moves):
    """"RRGD" as "right x2, grab, down"."""
    out = []
    for action in moves:
        if out and out[-1][0] == action:
            out[-1][1] += 1
        else:
            out.append([action, 1])
    return ", ".join(WORDS[a] + (" x%d" % n if n > 1 else "") for a, n in out)


def cap(difficulty):
    return 2 if difficulty == "hard" else 3


def target(room, found_here):
    """The first listed glitch of the room that is not logged yet, or None (all found, or an honest room)."""
    for entry in room.data["glitches"]:
        if entry["id"] not in found_here:
            return entry
    return None


def key(room, found_here):
    entry = target(room, found_here)
    return "%s:%s" % (room.id, entry["id"] if entry else "none")


def squares(room, entry):
    """Two squares that matter for this glitch: what you use, and where the rule gives way."""
    state = room.start
    for action in entry["route"]:
        before = state
        state, events = rules.step(room, state, action)
        if entry["id"] in events:
            break
    moved_from = [b for b in before.boxes if b not in state.boxes]
    moved_to = [b for b in state.boxes if b not in before.boxes or state.boxes.count(b) > before.boxes.count(b)]
    event = entry["id"]
    first = before.you
    last = state.you
    if event.startswith("box"):
        first, last = (moved_from or [before.you])[0], (moved_to or [state.you])[0]
    elif event in ("door_no_key", "key_spare"):
        opened = sorted(state.doors - before.doors) or [state.you]
        first, last = (sorted(room.start.keys) or [before.you])[0], opened[0]
    elif event == "carry_two":
        keys = sorted(room.start.keys)
        first, last = keys[0], keys[-1]
    elif event == "item_copy":
        first, last = sorted(room.start.keys)[0], state.you
    elif event == "gate_closed":
        first = sorted(room.plates)[0]
    elif event == "short_toll":
        first = sorted(room.start.coins)[0] if room.start.coins else before.you
    elif event == "double_coin":
        taken = sorted(before.coins - state.coins)
        first, last = before.you, (taken or [state.you])[0]
    elif event in ("belt_leap",):
        belts = [s for s in room.belts if s in (before.you, state.you) or abs(s - state.you) in (1, 2, room.width, 2 * room.width)]
        first = sorted(belts or room.belts)[0]
        if moved_to:
            last = moved_to[0]
    if first == last:
        first = room.start.you
    return (first, last)


def rung_text(room, found_here, rung):
    """The words of one rung (1 nudge, 2 hint, 3 answer)."""
    entry = target(room, found_here)
    if entry is None:
        if room.data["glitches"]:
            return "You have logged everything this room has."
        return ("Read the card again. Some rooms are exactly what they say.", "Nothing here is broken. Leave by the exit.",
                "Answer: there is no glitch. Leave by the exit, then sign the room off.")[rung - 1]
    if rung == 1:
        return "Nudge: the weakest rule on the card is \u201c%s\u201d" % rules.EVENTS[entry["id"]][0]
    if rung == 2:
        return "Hint: %s Look at squares 1 and 2." % LOOK[entry["flag"]]
    return "Answer from a fresh room: %s." % words(entry["route"])


def view(state, difficulty, room):
    found_here = state.found.get(room.id, {})
    k = key(room, found_here)
    opened = min(state.rungs.get(k, 0), cap(difficulty))
    entry = target(room, found_here)
    return {
        "rungs": opened,
        "lines": [rung_text(room, found_here, n) for n in range(1, opened + 1)],
        "button": LABELS[opened] if opened < cap(difficulty) else ("Hard has no answer step" if difficulty == "hard" else LABELS[3]),
        "more": opened < cap(difficulty),
        "can_play": opened >= 3 and entry is not None,
    }


def highlighted(state, difficulty, room):
    found_here = state.found.get(room.id, {})
    entry = target(room, found_here)
    if entry is None or min(state.rungs.get(key(room, found_here), 0), cap(difficulty)) < 2:
        return ()
    return squares(room, entry)


assert set(LOOK) == set(quirks.FLAGS), "every flag needs a hint line"
assert rooms.TOTAL
