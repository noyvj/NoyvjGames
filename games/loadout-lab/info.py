"""Loadout Lab -- the About page: what the game is, how it works, what inspired it and what it will never do.

Quarry Lab, Quill and every part and number are invented. The two notes under "What inspired it" were read from the named pages on the date given and
are reworded here."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"

FRAMING = ("Loadout Lab is a game. Quarry Lab, its inventory robot Quill, all 24 parts and every number on them are invented: they are puzzle rules, not "
           "facts about real machines.")

FACTS = (
    {"id": "synergy", "heading": "More than the sum",
     "fact": "Synergy is the idea that two or more things together can have a greater effect than their separate effects added up.",
     "tie_in": "The pair bonuses work that way: two parts that share a trait multiply a stat instead of only adding to it.",
     "source": {"title": "Synergy", "publisher": "Wikipedia", "url": WIKI + "Synergy", "date_read": DATE_READ}},
    {"id": "throttle", "heading": "Slowing down to cool down",
     "fact": "Many computer chips can lower their own clock speed, which cuts the heat they make; this throttling can protect an overheating system.",
     "tie_in": "That suggested the Heat limit, where a build that runs too hot loses Speed. The number 20 and the halving are made up.",
     "source": {"title": "Dynamic frequency scaling", "publisher": "Wikipedia", "url": WIKI + "Dynamic_frequency_scaling", "date_read": DATE_READ}},
)

HOW = (
    "Pick one Core, one Drive, one Frame and one Tool. Every part is on the shelf from the start and never runs out.",
    "The numbers are added up, then the bench condition, added pair bonuses, Tool conversions and multiplying pair bonuses, in that order. "
    "The Why list shows every step. Halves are rounded down.",
    "Heat above 20 halves Speed. No stat goes below zero.",
    "Run a build to check it. It passes when it meets every line of the brief. Each different passing build goes into the Build Book.",
    "Every bench hides one Broken build: the only build with the most of the brief's headline stat. It does not have to pass. Running it files a "
    "Broken stamp.",
    "A chapter opens when five challenges of the one before are passed. Inside a chapter, any order.",
)

PLEDGE = (
    "Nothing is timed. There is no streak, energy or daily anything.",
    "Nothing is lost. A run that misses costs nothing, parts are never used up and a passed challenge stays passed.",
    "No luck: the same parts give the same numbers every time, and every challenge has been checked by a program to be solvable.",
    "Hints are free and only come when you ask. Broken builds are welcome here, never banned.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Everything is named in words as well as "
    "drawn.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "What inspired it",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
