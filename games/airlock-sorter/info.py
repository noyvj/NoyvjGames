"""Airlock Sorter -- the About page: what the game is, how it works and what it will never do. Everything in it is invented."""

FRAMING = ("Airlock Sorter is a made-up job on a made-up station. Tamber Station, its parcels, its watches and its night supervisor are all "
           "invented; none of it is advice about real cargo or real airlocks.")

HOW = (
    "Read the rule card from the top. The first line that fits the parcel wins, and the last line catches everything else.",
    "Send the parcel to the Stores (left), the Lab (down) or back out of the Airlock (right).",
    "Keys: left, down and right arrows, or 1, 2, 3, or A, S, D. Space carries on, P pauses, H asks for a suggestion.",
    "Choose Practice (no clock), Slower, Normal or Faster. You can change it at any time.",
    "Finish a shift to earn its mission patch. A shift with nothing in the catch net adds a star rim.",
)

PLEDGE = (
    "The clock is optional. Practice has none, and every patch and star can be earned there.",
    "Nothing is lost: a miss goes to the catch net, you are told which line applied, and the shift carries on.",
    "No luck is needed: every parcel has exactly one right answer, printed on the card.",
    "Free, with nothing to buy. No daily streak and no deadline to come back.",
    "No sound unless you switch it on, and every effect can be switched off.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "What it will never do", "pledge": list(PLEDGE)}
