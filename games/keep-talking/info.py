"""Tern Locker -- the About page: what the game is, how two players use it, where the idea of talking across a gap comes from, and what it will never do.

The Tern Locker and Pim are invented. The facts below were read from the named pages on the date given and are reworded here, never copied. When About is
opened the page also tries to read the article summaries live and names the day it did; if that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Tern Locker is a story: a sealed salvage vault, opened one module at a time. One seat sees the panel, the other holds the manual, and neither can "
           "open a door alone. Nothing blows up, nothing is timed and nobody is in danger. A wrong answer only asks you to check again.")

LIVE_SOURCES = (
    {"title": "Information gap task", "publisher": "Wikipedia", "url": WIKI + "Information_gap_task", "api": API + "Information_gap_task"},
    {"title": "Cooperative video game", "publisher": "Wikipedia", "url": WIKI + "Cooperative_video_game", "api": API + "Cooperative_video_game"},
)


def _wiki(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "gap", "heading": "The information gap",
     "fact": "Language teachers use \"information gap\" tasks, where each learner is missing something and has to talk with a classmate to fill it in.",
     "tie_in": "Every module here is split that way: each seat holds what the other needs.", "source": _wiki("Information gap task", "Information_gap_task")},
    {"id": "coop", "heading": "Playing as a team",
     "fact": "A cooperative video game lets players work together as teammates, on one device or over a network.",
     "tie_in": "Here the only link between the two devices is what you say to each other.",
     "source": _wiki("Cooperative video game", "Cooperative_video_game")},
)

HOW = (
    "Pick a job. Every one of the 36 is open from the start.",
    "Play solo: choose which half you hold, and ask Pim, the maintenance bot, about the other half.",
    "Or play together: copy the invite link, or read the short job code aloud. One of you takes the panel, the other the manual. Talk in whatever voice or "
    "text app you already use; the game has no chat.",
    "Agree on an answer and enter it. In a two-player game each of you enters it on your own device.",
    "A wrong answer costs nothing. Try again as often as you like.",
    "Both halves are made from the job code on your own device. Nothing about you or your friend is sent anywhere.",
)

PLEDGE = (
    "Nothing is timed. Nothing is lost. There is no luck you need.",
    "No chat, no names, no friend required: everything can be finished solo.",
    "Hints are free and only open when you ask.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How to play", "how": list(HOW), "facts_heading": "Where the idea comes from",
            "facts": [dict(f) for f in FACTS], "pledge_heading": "What it will never do", "pledge": list(PLEDGE),
            "live": [dict(s) for s in LIVE_SOURCES], "date_read": DATE_READ}
