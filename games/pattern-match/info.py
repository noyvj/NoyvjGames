"""Pattern Match -- the About page: what the game is, how it works, where the idea comes from and what it will never do.

The listening post Needle, the Tern and her crew are invented. Regular expressions are real. The facts below were read from the named pages on the date
given and are reworded here, never copied. When About is opened the page also tries to read the article summaries live (app-4-kit.js) and names the day it
did; if that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
HOWTO = "https://docs.python.org/3/howto/regex.html"

FRAMING = ("Pattern Match is a story: the listening post Needle, the survey ship Tern and her crew are invented. The patterns are real: they are regular "
           "expressions, a tool used in editors, search and programming.")

LIVE_SOURCES = (
    {"title": "Regular expression", "publisher": "Wikipedia", "url": WIKI + "Regular_expression", "api": API + "Regular_expression"},
    {"title": "Stephen Cole Kleene", "publisher": "Wikipedia", "url": WIKI + "Stephen_Cole_Kleene", "api": API + "Stephen_Cole_Kleene"},
)


def _wiki(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "kleene", "heading": "Where they came from",
     "fact": "The mathematician Stephen Cole Kleene described them in 1951, calling the things they match regular events, while studying early artificial "
             "neural networks.",
     "tie_in": "The * you type is often called the Kleene star.", "source": _wiki("Regular expression", "Regular_expression")},
    {"id": "thompson", "heading": "Into the text editor",
     "fact": "From 1968 Ken Thompson built Kleene's notation into the QED text editor, later added it to the Unix editor ed, and that work led to the "
             "program grep.",
     "tie_in": "Filtering lines, as this receiver does, is what grep is for.", "source": _wiki("Regular expression", "Regular_expression")},
    {"id": "python", "heading": "The same marks in Python",
     "fact": "Python's re module reads these marks. This game has its own small matcher for a subset of them, checked by tests to agree with re on that "
             "subset, so a tangled pattern can never freeze the page.",
     "tie_in": "What you learn here works there; re also knows many more marks than these.",
     "source": {"title": "Regular Expression HOWTO", "publisher": "Python documentation", "url": HOWTO, "date_read": DATE_READ}},
)

HOW = (
    "Each tape shows lines marked Keep or Static. Type one pattern that catches every Keep line and no Static line.",
    "A pattern can match anywhere in a line unless ^ or $ holds it to an end. Capitals matter.",
    "A second, unseen tape of lines of the same kind must pass too, so typing out the lines you see does not work.",
    "Par is the length of the shortest pattern known for the tape. Matching it earns a small mark; nothing needs it.",
    "On Pull It Out tapes, what each pair of ( ) catches is shown beside the line and has to be the asked-for value.",
    "Every tape is open from the start. The order is only a suggestion.",
)

PLEDGE = (
    "Nothing is timed. A tape waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. Wrong patterns cost nothing, and a cleared tape stays cleared.",
    "No randomness: practice tapes are made from their code, and every tape has been checked by a program to have a pattern that clears it.",
    "Hints are free and only come when you ask. The answer is three presses away, and the tape still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every mark is also written in words.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real idea",
            "facts": [dict(f) for f in FACTS], "live": [dict(s) for s in LIVE_SOURCES], "pledge_heading": "What this game will never do",
            "pledge": list(PLEDGE)}
