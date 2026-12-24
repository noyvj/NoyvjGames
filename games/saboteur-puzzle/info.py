"""Saboteur Puzzle -- the About page: what the game is, how it works, where this kind of puzzle comes from and what it will never do.

The ship Pallas and her crew are invented. The puzzle tradition is real. The facts below were read from the named pages on the date given and are
reworded here, never copied. When About is opened the page also tries to read the article summaries live (app-4-kit.js) and names the day it did; if
that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Saboteur Puzzle is a story: the long-haul ship Pallas and all her crew are invented. You are the quartermaster, the one person with no "
           "reason to lie. Nobody is hurt: sabotage here is a stuck door or a muted alarm, and there is always a small reason.")

LIVE_SOURCES = (
    {"title": "Knights and knaves", "publisher": "Wikipedia", "url": WIKI + "Knights_and_Knaves", "api": API + "Knights_and_Knaves"},
    {"title": "Raymond Smullyan", "publisher": "Wikipedia", "url": WIKI + "Raymond_Smullyan", "api": API + "Raymond_Smullyan"},
)


def _wiki(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "knights", "heading": "Knights and knaves",
     "fact": "A classic family of logic puzzles is set on an island of knights, who always tell the truth, and knaves, who always lie.",
     "tie_in": "The crew of the Pallas are a softer version: a saboteur may say anything, true or not.", "source": _wiki("Knights and knaves", "Knights_and_Knaves")},
    {"id": "smullyan", "heading": "Who named them",
     "fact": "The logician and magician Raymond Smullyan (1919 to 2017) coined the knights and knaves name in his 1978 book What Is the Name of "
             "This Book?",
     "tie_in": "He made the puzzles funny as well as exact.", "source": _wiki("Knights and knaves", "Knights_and_Knaves")},
    {"id": "kraitchik", "heading": "Older still",
     "fact": "A similar puzzle had already appeared in Maurice Kraitchik's book Mathematical Recreations.",
     "tie_in": "Sorting the truthful from the rest is an old pastime.", "source": _wiki("Knights and knaves", "Knights_and_Knaves")},
)

HOW = (
    "Read what each of the crew said. Find the choice of saboteur for which everyone who must tell the truth can have told it.",
    "Mark statements True or False and crew Honest, Could lie or Saboteur as you go. The notebook is yours: the game never fills it in.",
    "The contradiction check (on unless you turn it off) outlines marks that cannot all be right together. It judges only what you have marked, so it never gives the answer away.",
    "Name the saboteur when you are sure. A wrong name shows the statements that do not fit, and you try again.",
    "Every case has exactly one answer, proved by a solver, and no single statement gives it away.",
    "Every case is open from the start. The order is only a suggestion. Any case can be reopened.",
)

PLEDGE = (
    "Nothing is timed. Nothing is lost. There is no luck.",
    "Hints are free and only open when you ask.",
    "No ads inside the puzzle, no streaks to keep, nothing to buy.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How to play", "how": list(HOW), "facts_heading": "Where this kind of puzzle comes from",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What it will never do", "pledge": list(PLEDGE),
            "live": [dict(s) for s in LIVE_SOURCES], "date_read": DATE_READ}
