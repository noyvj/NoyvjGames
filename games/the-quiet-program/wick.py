"""The Quiet Program -- Wick: its faults (posted, fixed rules, never hidden), its three lamps and how it feels.

A fault is a rule of the puzzle, applied by plan.py. Mood depends on how much of tonight's post has arrived and on nothing else."""

# id: (short name, the rule in words; %s is the line Wick looks past)
FAULTS = {
    "forgets": ("Forgets the first line",
                "Wick loses the first line of a beat unless that line is “Remember this”. Said once, it keeps hold for that beat and the next."),
    "echo": ("Repeats after a flicker",
             "When a message crosses a flickering line, Wick says it over again in the next beat, so one line fewer fits in that beat."),
    "ignores": ("Looks past one line",
                "Wick passes over the %s line unless you nudge it earlier in the same beat."),
    "shy": ("Shy of silence",
            "If nothing moves in a beat, Wick sends something itself: the first waiting message (A before B) takes the first working line from where it is."),
}
ORDER = ("forgets", "echo", "ignores", "shy")
CLEAR_HEADED = "Wick is clear-headed tonight. It will do exactly what you say."

MOODS = (
    # (words, lamps lit of three)
    ("Listening", 1),
    ("Hopeful", 2),
    ("Bright", 3),
)


def mood(arrived, wanted):
    """(words, lamps): a function of the delivered share only."""
    if wanted and arrived >= wanted:
        words, lamps = MOODS[2]
    elif arrived:
        words, lamps = MOODS[1]
    else:
        words, lamps = MOODS[0]
    return {"words": words, "lamps": lamps}
