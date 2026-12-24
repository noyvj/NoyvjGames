"""Memory Archivist -- the About page: what the game is, how it works, what inspired it and what it will never do.

The station, its crew and HALCY are invented. The two notes under "What inspired it" were read from the named pages on the date given and are reworded here."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"

FRAMING = ("Memory Archivist is a story. Tern Station, the four people who lived there and HALCY, the caretaker AI, are all invented. "
           "Nothing in it is about a real computer system or a real person.")

FACTS = (
    {"id": "bitrot", "heading": "Memories that wear out",
     "fact": "Stored digital data can slowly and quietly become corrupted, even when nothing reads it. This is called data degradation, or bit rot.",
     "tie_in": "That is the picture behind HALCY's corrupted scraps. The game's way of cleaning one is made up.",
     "source": {"title": "Data degradation", "publisher": "Wikipedia", "url": WIKI + "Data_degradation", "date_read": DATE_READ}},
    {"id": "narrator", "heading": "A narrator who may be wrong",
     "fact": "An unreliable narrator is one who cannot be fully trusted. The term was coined by the critic Wayne C. Booth in 1961.",
     "tie_in": "HALCY tells the truth as it remembers it, which is not always what happened.",
     "source": {"title": "Unreliable narrator", "publisher": "Wikipedia", "url": WIKI + "Unreliable_narrator", "date_read": DATE_READ}},
)

HOW = (
    "Each memory is cut into scraps. Put them on the strip, first at the top, in the order they happened.",
    "The chips on a scrap are your clues: a time of day, the state of something that changes, or a line it speaks of or comes just after. Read \"How the scraps fit\" for each one.",
    "Exactly one order fits every clue, and every memory has been checked by a program to be solvable by reasoning, with no guessing.",
    "Some scraps are corrupted and hide their chips. Clean one to read them. Cleaning is free.",
    "Check says how many scraps are in the right place, never which ones. When the last one fits, the memory plays and joins the Archive.",
    "A bank opens when five memories of the one before are restored. Inside a bank, any order.",
)

PLEDGE = (
    "Nothing is timed. A memory waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. A restored memory stays restored, and you can scatter it and try again.",
    "No randomness: a memory is scattered the same way every time.",
    "Hints are free and only come when you ask. The full order is three presses away, and the memory still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "What inspired it",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
