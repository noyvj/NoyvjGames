"""Anomaly Catalogue -- the About page: what the game is, how it works, the one real topic it mentions and what it will never do.

Station Ninefold, its rooms and everything in them are invented. The only real-world matter is the short note on change blindness; its bundled
words are our own summary of the Wikipedia article named below, read on the date given."""

DATE_READ = "2026-12-24"
CHANGE_URL = "https://en.wikipedia.org/wiki/Change_blindness"
CHANGE_API = "https://en.wikipedia.org/api/rest_v1/page/summary/Change_blindness"

FRAMING = ("Anomaly Catalogue is a story: you are the night surveyor of Station Ninefold, an empty facility that is slightly wrong. The station, its "
           "rooms and everything in them are made up. Nothing here hurts, chases or jumps out.")

FACTS = (
    {"id": "change_blindness", "heading": "Why a change can be hard to see",
     "fact": "Change blindness is the name for not noticing a change in something you are looking at. Researchers link it to the limits of attention.",
     "tie_in": "That is why the Last Survey frame is always there to look back at, as often as you like.",
     "source": {"title": "Change blindness", "publisher": "Wikipedia", "url": CHANGE_URL, "date_read": DATE_READ}, "api": CHANGE_API},
)

HOW = (
    "Each room has two frames: Last Survey (how it was) and Now. Flip between them with Compare, or show both side by side.",
    "Tap something that differs, in either frame. Then name its kind: Missing, Added, Moved, Changed, Wrong light, Impossible or Sound mark.",
    "A right kind files the entry in your Field Catalogue. A wrong kind just asks you to try another. A tap on nothing costs nothing.",
    "Look closer magnifies part of a room. The list view names every object in either frame, for screen readers and for checking.",
    "A room is Surveyed when everything in it is filed. Each floor opens when 3 rooms of the floor below are surveyed.",
)

PLEDGE = (
    "Nothing is timed. No frame flashes on a timer, and leaving changes nothing.",
    "Nothing is lost. There are no lives, penalties or wrong-answer counts, and filed entries stay filed.",
    "No randomness: a program compares every pair of frames and checks that what differs is exactly what can be filed.",
    "Hints are free and only come when you ask.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Differences are told by shape and words, "
    "not by colour alone.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "One real thing",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
