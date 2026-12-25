"""Glitch Hunter -- the About page: what the game is, how it works, what is real and what it will never do.

The lab, its rooms, the tester and every defect are invented. The three famous glitches are real; each card is reworded from the Wikipedia
article named on it, read on the date given, and the page can read the article again on request."""

DATE_READ = "2026-12-24"

FRAMING = ("Glitch Hunter is a story: the lab, the company that left it, the tester before you and every room are made up. Nothing here touches "
           "your browser or this site. A glitch is only a rule of the little room giving way, and Reset puts it back.")

# `check` is a phrase that the article held on the date read; the page looks for it again when asked.
FACTS = (
    {"id": "pacman", "heading": "Pac-Man level 256",
     "fact": "In the arcade game Pac-Man, a number overflowing makes the 256th level load wrongly, so it cannot be finished. Players call it "
             "the kill screen.",
     "tie_in": "The same family as the Wrap quirk: a count with nowhere left to go.",
     "title": "Pac-Man", "check": "integer overflow"},
    {"id": "minus", "heading": "The Minus World",
     "fact": "In Super Mario Bros. (1985), slipping through a wall in World 1-2 and taking a warp pipe can send you to a level shown as "
             "World -1, an underwater level that loops and cannot be beaten.",
     "tie_in": "Walls are only as solid as the code that checks them.",
     "title": "Minus World", "check": "World -1"},
    {"id": "invaders", "heading": "Space Invaders speeding up",
     "fact": "In Space Invaders (1978), its creator found that the processor drew each frame faster when fewer aliens were left, so the last "
             "ones move quickest. The speed-up stayed in the game.",
     "tie_in": "Some side effects are kept and called design.",
     "title": "Space Invaders", "check": "fewer aliens"},
)

HOW = (
    "Each room has a card of rules. Move with the arrows, pick up and put down with Grab, and try to make one of the rules untrue.",
    "When a rule gives way the room stamps GLITCH and your exact moves go into the Glitch Log.",
    "You can leave by the exit any time. Reset is free and puts the room back exactly as it was.",
    "Some rooms have nothing wrong with them. Leave by the exit without breaking anything, then sign the room off.",
    "Free Poke keeps the exit from ending the attempt, and still logs what you find.",
    "Every room is open from the start, in any order.",
)

PLEDGE = (
    "Nothing is timed. There is no energy, no daily anything and no luck: a room behaves the same way every time.",
    "Nothing is lost. A logged glitch stays logged, and there is no penalty for a reset, a hint or a wrong sign-off.",
    "Every room was searched by a program: its glitches are the ones in the log, and it can be left without breaking anything.",
    "The glitches are puzzle rules, not real exploits. There are no crash screens and nothing can harm your device or your save.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Everything is written in words as "
    "well as drawn.",
)


def fact_view(fact):
    title = fact["title"].replace(" ", "_")
    return {"id": fact["id"], "heading": fact["heading"], "fact": fact["fact"], "tie_in": fact["tie_in"], "check": fact["check"],
            "api": "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&origin=*&redirects=1&titles=" + title,
            "source": {"title": fact["title"], "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/" + title,
                       "date_read": DATE_READ}}


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "Famous glitches",
            "facts": [fact_view(f) for f in FACTS], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
