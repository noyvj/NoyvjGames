"""Orbit Maths -- the About page: what the game is, how it works, the real figures it uses (with where they were read), and what it will never do.

Pellam Pad, Heron, and its crew are invented. The real figures are on the Real figures sheets only; they were read from the named pages on the date given."""

import facts
import units

WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Orbit Maths is a story: Pellam Pad, the rocket Heron and the crew are invented, and the numbers on the checklist are made up to be clean. "
           "The sheets never claim engineering accuracy beyond the numbers they give. Real figures are only on the Real figures sheets.")

LIVE_SOURCES = tuple({"title": title, "publisher": "Wikipedia", "url": WIKI + page, "api": API + page} for title, page in (
    ("International Space Station", "International_Space_Station"), ("Falcon 9", "Falcon_9"), ("Escape velocity", "Escape_velocity")))

TIE = {"earth": "Used on the Real figures sheets about orbits and weight.", "moon": "Used on the Real figures sheets about the Moon.",
       "iss": "Used on the Space Station sheets.", "falcon": "Used on the launch vehicle sheets.",
       "light": "Used on the sheet about a message reaching the Moon."}
HEADINGS = {"earth": "The Earth", "moon": "The Moon", "iss": "The Space Station", "falcon": "A real launch vehicle", "light": "Light"}

PLEDGE = (
    "Nothing is timed. A launch has no countdown here: it begins when you press Launch. There is no streak, energy or daily anything.",
    "Nothing is lost. A wrong answer costs nothing, tries are unlimited, and a ticked item stays ticked.",
    "No luck: every checklist item is fixed and checked by a program. Practice numbers come from a seed you can see and type again.",
    "Hints are free and only come when you ask. The answer is one press away, and the item still ticks.",
    "No sound unless you switch it on in Settings, no purchases and no leaderboards. Every state is also written in words.",
)

HOW = (
    "Read the sheet. The numbers it gives are all you need, with a calculator on every sheet.",
    "Type or dial an answer, or press the one you choose, then Check it.",
    "A right answer ticks the item and lights part of the rocket. A wrong one just says not yet.",
    "Every stage and item is open from the start. The order is a suggestion.",
    "The Practice Pad makes fresh numbers for any stage. The Notebook fills as you use each method.",
)


def _figure_line(key):
    value, unit, label, _source = facts.FIGURES[key]
    return "%s: %s." % (label, units.with_word(value, unit))


def facts_view():
    out = []
    for sid, heading in HEADINGS.items():
        lines = [_figure_line(k) for k, f in facts.FIGURES.items() if f[3] == sid]
        out.append({"id": sid, "heading": heading, "fact": " ".join(lines), "tie_in": TIE[sid], "source": facts.source(sid)})
    return out


def view():
    return {"framing": FRAMING, "date_read": facts.DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real figures",
            "facts": facts_view(), "live": [dict(s) for s in LIVE_SOURCES], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
