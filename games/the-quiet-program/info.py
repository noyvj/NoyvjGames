"""The Quiet Program -- the About page: what the game is, the fiction note, how it works, a little real background and what it will never do.

Wick, the Harrow Net and everyone who writes on it are invented. The notes under "How real networks route" were read from the named Wikipedia
pages on the date given and are reworded here. When About is opened the page also tries to read the summaries live (app-4-kit.js) and names the
day it did; if that fails these notes stand, with their own date."""

DATE_READ = "2026-12-25"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("The Quiet Program is a story, and more a game than a lesson. Wick, the Harrow Net, its stations and its post are invented, and so are "
           "Wick's habits: they are puzzle rules, not how any real program behaves. Wick forgets things gently. Nobody is harmed and nothing is lost.")


def _source(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


LIVE_SOURCES = (
    {"title": "Routing", "publisher": "Wikipedia", "url": WIKI + "Routing", "api": API + "Routing"},
    {"title": "FidoNet", "publisher": "Wikipedia", "url": WIKI + "FidoNet", "api": API + "FidoNet"},
)

FACTS = (
    {"id": "routing", "heading": "Choosing a path",
     "fact": "Routing means picking the path that traffic takes through a network. Routers keep routing tables that record ways to different destinations.",
     "tie_in": "In the game you are the routing table, and Wick asks you one beat at a time.",
     "source": _source("Routing", "Routing")},
    {"id": "packets", "heading": "Store, then forward",
     "fact": "In the early 1960s Paul Baran, and in 1965 Donald Davies, independently worked out ways to send data in small addressed blocks passed "
             "along from node to node. Davies coined the name packet switching.",
     "tie_in": "Wick's messages hop one line a beat and wait at a station in between.",
     "source": _source("Packet switching", "Packet_switching")},
    {"id": "fidonet", "heading": "Mail by night",
     "fact": "FidoNet, begun around 1984 around Tom Jennings' Fido bulletin board software, held messages and passed them between boards over telephone "
             "lines, often late at night when calls cost less.",
     "tie_in": "An old-fashioned kind of patience that the Harrow Net borrows.",
     "source": _source("FidoNet", "FidoNet")},
)

HOW = (
    "Each Evening is one net. Every message needs to reach its address, some by a certain beat.",
    "In a beat you give Wick a few advice lines. A line carries one message one step, and each network line carries one message a beat.",
    "Send the beat and Wick carries it out. A message that has moved cannot move again until the next beat.",
    "Solid lines work, dashed lines flicker (odd beats only), broken lines never work.",
    "Wick's habits are on the fault card. They never change during an Evening and there is nothing hidden.",
    "Any result keeps the Evening. Delivering everything keeps a memory fragment too.",
    "A short-way mark means you delivered everything with as few advice lines as anyone could. Nothing needs it.",
)

PLEDGE = (
    "Nothing is timed. A beat happens only when you send it, and there is no streak, energy or daily anything.",
    "Nothing is lost. Step back and Restore are free and unlimited, and a kept Evening stays kept.",
    "No randomness: Wick behaves the same way every time, and every Evening has been checked by a program to be fully deliverable.",
    "Suggestions are free and only come when you ask. The whole plan is three presses away, and the Evening still counts.",
    "Every Evening and chapter is open from the start.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every state is also written in words.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW),
            "facts_heading": "How real networks route (background only)", "facts": [dict(f) for f in FACTS],
            "live": [dict(s) for s in LIVE_SOURCES], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
