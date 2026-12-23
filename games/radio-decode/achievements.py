"""Radio Decode -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from the filed messages, the wrong tries and the knob tally, never stored separately, so a loaded save and a played one can never
disagree. Every one can be earned on every difficulty, none is hidden, none rewards time or how often you come back, none needs luck, and every one shows
a number. None can be lost."""

import messages
import toolkit

SHARP_NEEDED = 10
TURNS_NEEDED = 200

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_signal", "First Signal", "Decode your first message.", "heard", 1),
    ("ten_heard", "Ten Heard", "Decode 10 messages.", "heard", 10),
    ("twenty_five_heard", "Twenty-Five Heard", "Decode 25 messages.", "heard", 25),
    ("fifty_heard", "Fifty Heard", "Decode all fifty messages.", "heard", messages.TOTAL),
    ("bits_and_bytes", "Bits and Bytes", "Decode all of the Night Band.", "band1", 10),
    ("morse_reader", "Morse Reader", "Decode all of Dots and Dashes.", "band2", 10),
    ("shift_worker", "Shift Worker", "Decode all of Shifted Voices.", "band3", 10),
    ("cross_wires", "Cross Wires Done", "Decode all of Cross Wires.", "band4", 10),
    ("long_call", "Long Call Answered", "Decode all of The Long Call.", "band5", 10),
    ("toolkit_full", "Toolkit Full", "File a message with every decoder.", "decoders", len(toolkit.IDS)),
    ("two_step", "Two-Step", "Decode a message that was coded twice.", "chained", 1),
    ("key_keeper", "Key Keeper", "Decode a key word's message and then use the word.", "keyed", 1),
    ("sharp_ear", "Sharp Ear", "Decode %d messages with no wrong File." % SHARP_NEEDED, "sharp", SHARP_NEEDED),
    ("late_listener", "Late Listener", "Turn the knob %d times." % TURNS_NEEDED, "turns", TURNS_NEEDED),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(filed, wrong, turns):
    """The numbers every achievement is read from: `filed` message ids, `wrong` id -> wrong tries, `turns` the knob tally."""
    known = [messages.BY_ID[mid] for mid in filed if mid in messages.BY_ID]
    steps = [[name for name, _s in messages.solution_steps(m)] for m in known]
    out = {"heard": len(known), "decoders": len(toolkit.decoders_used(steps)), "chained": sum(1 for s in steps if len(s) > 1),
           "keyed": sum(1 for m in known if m["key_from"] and m["key_from"] in filed),
           "sharp": sum(1 for m in known if not wrong.get(m["id"])), "turns": turns}
    for b in range(len(messages.BANDS)):
        out["band%d" % (b + 1)] = messages.band_count(filed, b)
    return out


def earned(fact_values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}
