"""Repair the Ship's Code: the About page (what the game is, how it works, what it will never do) and the "Afterward" cards about real software bugs.

The Wren is invented; the three bugs and the two Python notes are real. They were read from the named pages on the date given and are reworded here, never
copied. When About is opened the page also tries to read the three bug summaries live (app-5-kit.js) and names the day it did; if that fails these notes
stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
DOCS = "https://docs.python.org/3/"

FRAMING = ("The Wren and her broken systems are invented. The language you repair is a small, locked-down part of real Python: what you learn here works the "
           "same way in Python itself. It is a puzzle first and a lesson second.")


def _wiki(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


def _docs(title, page):
    return {"title": title, "publisher": "Python documentation (docs.python.org)", "url": DOCS + page, "date_read": DATE_READ}


FACTS = (
    {"id": "ariane", "heading": "Ariane 5, 1996: a number that did not fit",
     "fact": "About 37 seconds into its first flight on 4 June 1996, Ariane 5 flight 501 veered off course and was destroyed. Code reused from Ariane 4 "
             "turned a large decimal number into a small kind of whole number, which overflowed and shut down the guidance units.",
     "tie_in": "Changing one kind of number into another is never free.", "source": _wiki("Ariane flight V88", "Ariane_flight_V88")},
    {"id": "orbiter", "heading": "Mars Climate Orbiter, 1999: two sets of units",
     "fact": "The orbiter was lost on 23 September 1999. One program reported thruster impulse in pound-force seconds while the program reading it "
             "expected newton-seconds, so the spacecraft came far closer to Mars than planned.",
     "tie_in": "A wrong conversion factor gives answers that look reasonable.", "source": _wiki("Mars Climate Orbiter", "Mars_Climate_Orbiter")},
    {"id": "y2k", "heading": "Year 2000: two digits for a year",
     "fact": "Many programs kept a year as two digits to save space, so 2000 could look like 1900. After a great deal of repair work, most faults on "
             "1 January 2000 were minor, such as wrong dates on screens and printouts.",
     "tie_in": "Keeping only part of a name or a number can come back to bite.", "source": _wiki("Year 2000 problem", "Year_2000_problem")},
    {"id": "divide", "heading": "Python: two kinds of division",
     "fact": "`/` always gives a decimal number, even when it divides exactly; `//` rounds down to a whole number.",
     "tie_in": "Several of the Wren's bugs are one stroke short.", "source": _docs("An informal introduction to Python", "tutorial/introduction.html")},
    {"id": "rounding", "heading": "Python: halves round to even",
     "fact": "`round()` sends a value exactly halfway to the even neighbour, so round(0.5) is 0 and round(1.5) is 2.",
     "tie_in": "Worth knowing before you round a tank of fuel.", "source": _docs("Built-in functions: round", "library/functions.html#round")},
)

AFTERWARD = {"n4": "ariane", "n2": "orbiter", "w3": "y2k"}

LIVE_SOURCES = tuple({"title": title, "publisher": "Wikipedia", "url": WIKI + page, "api": API + page} for title, page in
                     (("Ariane flight V88", "Ariane_flight_V88"), ("Mars Climate Orbiter", "Mars_Climate_Orbiter"),
                      ("Year 2000 problem", "Year_2000_problem")))

HOW = (
    "Pick a system on the ship. Every chapter is open from the start; the order shown is a suggestion.",
    "Read what the system should do, then its tests. A test says what was asked and what should come back.",
    "Fix the code by typing, or switch to Tap words and swap one word at a time.",
    "Press Run tests. Every test turns to Pass or Fail. A few extra checks run too, so answering only the tests on screen is not enough.",
    "When everything passes the system lights up, and the Bug Bestiary notes the kind of bug you caught.",
)

PLEDGE = (
    "Nothing is timed. There is no countdown, streak or daily anything. The step limit on your code counts operations, not seconds.",
    "Nothing is lost. A failed run costs nothing, your code is kept, and a fixed system stays fixed.",
    "No randomness: the same code always gives the same result, and every system has been checked by a program to be fixable.",
    "Your code cannot reach your files or the network: it runs in a small interpreter of its own, inside this page.",
    "Hints are free and only come when you ask.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards.",
)


def fact(fact_id):
    return next(dict(f) for f in FACTS if f["id"] == fact_id)


def afterward(level_id):
    """The optional card shown once this system is fixed, or None."""
    return fact(AFTERWARD[level_id]) if level_id in AFTERWARD else None


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "Real bugs and Python notes",
            "facts": [dict(f) for f in FACTS], "live": [dict(s) for s in LIVE_SOURCES], "pledge_heading": "What this game will never do",
            "pledge": list(PLEDGE)}
