"""Orbital Postmaster -- the words on the About panel."""


def view():
    return INFO


FRAMING = ("You run the night sorting office of a small ring of stations. Everyone here is invented. Plan the whole round, launch it, and if "
           "something goes wrong, watch why and plan that part again.")

HOW = (
    "Each round has parcels waiting at stations. A letter on the map says what waits (arrow up) and what is wanted (arrow down).",
    "Add stops by tapping a station next to the last one. At a stop, tick the parcels to load there. The order you tick them is the order they go in.",
    "The chute is last in, first out: a station takes only the parcels on top that are addressed to it.",
    "Fuel is spent on every hop. Run out and the run stops there.",
    "Launch plays the plan stop by stop. If anything is left, the report says why, and you can re-route from any stop.",
    "Every round can be done, and the search that proved it also found the fewest fuel: match it for a Thrifty seal.",
)
PLEDGE = (
    "Nothing is timed and nothing is lost. A failed run costs nothing at all.",
    "No luck: the same plan always flies the same way.",
    "Free, no accounts needed, and no sound unless you switch it on.",
    "Suggestions appear only when you ask.",
)

INFO = {"framing": FRAMING, "how_heading": "How a round works", "how": list(HOW), "pledge_heading": "Our promises", "pledge": list(PLEDGE)}
