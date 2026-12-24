"""Derelict Garden -- the About page: what the game is, how it works, what is real and what it will never do.

The ship, its rarities and Moss are invented. The plant names, families and orders were read from GBIF, and the space-garden sentences from NASA, on the date
given; they are reworded here. Every need in the game is a puzzle rule, never growing advice."""

import plants_real

DATE_READ = plants_real.DATE_READ
GBIF_URL = "https://www.gbif.org/species/search"

FRAMING = ("Derelict Garden is a story: the ship, its garden deck, the ship-grown rarities and the little robot Moss are made up. The other 40 plants are "
           "real species, but what each one wants in this game is a puzzle rule, not gardening advice.")

FACTS = (
    {"id": "gbif", "heading": "Where the plant names come from",
     "fact": "GBIF, the Global Biodiversity Information Facility, keeps a shared index of species. Each real plant card shows the family and order GBIF "
             "gives for it.",
     "tie_in": "Open a card and press Read from GBIF now to see what it says today.",
     "source": {"title": "GBIF species", "publisher": "GBIF", "url": GBIF_URL, "date_read": DATE_READ}},
    {"id": "veggie", "heading": "Gardens in space",
     "fact": "NASA says its Veggie garden on the International Space Station has grown three types of lettuce, Chinese cabbage, mizuna mustard, red "
             "Russian kale and zinnia flowers.",
     "tie_in": "A few of the cards say when NASA has grown that plant.",
     "source": {"title": "Growing Plants in Space", "publisher": "NASA", "url": plants_real.NASA_URL, "date_read": DATE_READ}},
)

HOW = (
    "Each section is a small deck. Planted beds want things: light, water, soil, air, shade, or a certain neighbour.",
    "Choose a fixture, then an open square. Lamps light 2 squares each way and stop at the hull. Pipes, soil bags and shade panels serve the four squares "
    "beside them. A vent serves its whole row and column.",
    "A plant grows one step for each need met, up to full bloom when it has them all. The best step it reaches is kept for good.",
    "A section is Restored when every plant is in full bloom at the same time. Then its free Decorate mode opens.",
    "Pick a fixture up again any time. Moving things never hurts a plant.",
    "Every section is open from the start, in any order.",
)

PLEDGE = (
    "Nothing is timed. There is no watering schedule, no energy and no daily anything. Leaving changes nothing.",
    "Nothing is lost. Plants never shrink or wither, and every restored section stays restored.",
    "No randomness: every section was checked by a program to have a full-bloom layout.",
    "Hints are free and only come when you ask. On Easy, squares that would help are marked.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Everything is written in words as well as drawn.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "What is real",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
