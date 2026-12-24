"""Fog Rescue -- the About page: what the game is, how it works, what inspired it and what it will never do.

The Thornwick Wood, the travellers and the way every creature behaves are invented. The two notes under "What inspired it" were read from the named
pages on the date given and are reworded here."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"

FRAMING = ("Fog Rescue is a story. The Thornwick Wood, its keeper's cabin and everyone lost in it are invented, and so is the way each animal walks: "
           "they are puzzle rules, not facts about real animals.")

FACTS = (
    {"id": "wisp", "heading": "A light that leads home",
     "fact": "Folklore tells of the will-o'-the-wisp, a ghost light seen at night over bogs and marshes, said to mislead or to guide travellers.",
     "tie_in": "Here the lamp is the kind one: every light you choose is meant to bring someone nearer the door.",
     "source": {"title": "Will-o'-the-wisp", "publisher": "Wikipedia", "url": WIKI + "Will-o%27-the-wisp", "date_read": DATE_READ}},
    {"id": "owl", "heading": "The quiet one",
     "fact": "Most owls are nocturnal and can fly almost silently.",
     "tie_in": "That suggested the game's Owl, who crosses the dark over the trees. Its two-tile glide is made up.",
     "source": {"title": "Owl", "publisher": "Wikipedia", "url": WIKI + "Owl", "date_read": DATE_READ}},
)

HOW = (
    "Your flame stands on one lantern. Light another one within reach and the flame moves there; the old lantern goes out.",
    "Every lost one who can see the new light moves in their own way. Bring them all to the cabin, and each one who steps onto it stays.",
    "Fawn walks all the way. A traveller walks up to three steps. The Owl glides over trees to a lantern two tiles away or nearer. The Fox keeps two "
    "steps from the lamp. The Lamb trots after whoever is nearest.",
    "Distances are counted along the paths, never through trees (except for the Owl).",
    "A flame mark means you used as few lanterns as anyone could. Nothing needs it.",
    "A chapter opens when five woods of the one before are cleared. Inside a chapter, any order.",
)

PLEDGE = (
    "Nothing is timed. A wood waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. A lost one who is not led simply waits; Step back and Restore are free and unlimited, and a cleared wood stays cleared.",
    "No randomness: a wood behaves the same way every time, and every wood has been checked by a program to be solvable.",
    "Hints are free and only come when you ask. The full route is three presses away, and the wood still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Everyone is named in words as well as drawn.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "What inspired it",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
