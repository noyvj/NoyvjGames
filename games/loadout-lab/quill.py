"""Loadout Lab -- Quill, the lab's inventory robot, says a few dry words about each run. Which line is chosen depends only on the build."""

LINES = {
    "broken": ("That is not in the manual. I have stamped it anyway.", "I will need a bigger clipboard.", "Stock check: one rulebook, slightly bent.",
               "Remarkable. Please do not show the safety officer."),
    "pass": ("Filed. It meets every line.", "That will do nicely.", "Logged, labelled and on the shelf.", "All dials in order.",
             "Neat. I like a build that fits."),
    "again": ("Already on file. Still works.", "I have that one. It has not changed.", "Seen it. Good build both times."),
    "fail": ("Close is a number too.", "Not this time. The parts are all still here.", "Nothing broke. Try another part.",
             "The dials disagree with the brief."),
}


def say(kind, code):
    lines = LINES[kind]
    return lines[sum((n + 1) * int(ch) for n, ch in enumerate(code)) % len(lines)]
