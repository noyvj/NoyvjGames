"""The About page: the fiction notice, how it works and what the game will never do. The sources themselves come from sources_read.py."""

from sources_read import DATE_READ, SOURCES

FRAMING = ("Three Sides of the Story is fiction. Calder Weir, its people, its reservoir and everything that happens in this week are invented. "
           "Only the fact cards are about the real world, and each names the page it was read from.")

HOW = (
    "Play the same dry week as Ilse, Dev or Rosa. Each thread is fourteen short scenes; pick an answer and the week moves on.",
    "Ten moments happen in all three threads. Compare shows the other sides only after you have played them.",
    "Trust and Fairness belong to the thread you are in. The reservoir is shared: what one person did earlier in the week changes what the others are told.",
    "The other threads never lock a choice.",
    "Rewind to any earlier answer whenever you like. What you have collected stays.",
    "The Council is a fourth, short thread, open from the start. It remembers what you did in the other three.",
)

PLEDGE = (
    "Nothing is timed. There is no streak, energy or daily anything.",
    "Nothing is lost. Rewind is free and unlimited, and what you have seen stays seen.",
    "No randomness: the same answers always lead to the same week.",
    "Nobody is the villain and nobody is perfect. No ending is the winning one.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards.",
)


def view():
    used = [{"title": t, "publisher": p, "url": u, "date_read": DATE_READ} for t, p, u in SOURCES.values()]
    return {"framing": FRAMING, "date_read": DATE_READ, "how": list(HOW), "pledge": list(PLEDGE), "sources": used}
