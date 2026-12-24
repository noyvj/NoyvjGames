"""Query the Archive -- the About page: what the game is, how it works, the real facts behind it (with where they were read), and what it will never do.

Cinder Station, its people, ships and records are invented. SQL and SQLite are real. The facts below were read from the named pages on the date given
and are reworded here, never copied. When About is opened the page also tries to read the SQL and SQLite summaries live from Wikipedia
(app-4-kit.js) and names the day it did; if that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Query the Archive is a story: Cinder Station, its crew, ships and records are invented. The query language is real, and the Archive is a real "
           "database running in your browser. This is more a game than a course: it shows a small, friendly part of SQL.")

LIVE_SOURCES = (
    {"title": "SQL", "publisher": "Wikipedia", "url": WIKI + "SQL", "api": API + "SQL"},
    {"title": "SQLite", "publisher": "Wikipedia", "url": WIKI + "SQLite", "api": API + "SQLite"},
)


def _source(title, publisher, url):
    return {"title": title, "publisher": publisher, "url": url, "date_read": DATE_READ}


FACTS = (
    {"id": "history", "heading": "Where the words come from",
     "fact": "SQL was designed at IBM by Donald Chamberlin and Raymond Boyce after they learned about Edgar Codd's relational model in the early 1970s. "
             "It was first called SEQUEL and was renamed because that name was a trademark. ANSI adopted it as a standard in 1986 and ISO in 1987.",
     "tie_in": "SELECT, FROM and WHERE, the words you place with the chips, come from that line of work.",
     "source": _source("SQL", "Wikipedia", WIKI + "SQL")},
    {"id": "sqlite", "heading": "The database in the game",
     "fact": "SQLite was designed by D. Richard Hipp in 2000. It is a small library built into other programs, with no separate server to run, and it is "
             "in the public domain.",
     "tie_in": "The Archive is a SQLite database held in your browser's memory, built afresh from fixed records each time the page loads.",
     "source": _source("SQLite", "Wikipedia", WIKI + "SQLite")},
    {"id": "select", "heading": "Asking changes nothing",
     "fact": "SQLite's documentation states that a SELECT statement does not make any changes to the database.",
     "tie_in": "That is why the Archive can let you ask anything: a question only reads.",
     "source": _source("SELECT", "sqlite.org", "https://sqlite.org/lang_select.html")},
    {"id": "authorizer", "heading": "A lock on the door",
     "fact": "SQLite can call an authorizer while it reads a statement, to allow or refuse each action. It is meant for SQL that comes from an "
             "untrusted source, such as text a user types.",
     "tie_in": "The Archive's authorizer allows reading and nothing else, on top of a read-only setting.",
     "source": _source("Compile-Time Authorization Callbacks", "sqlite.org", "https://sqlite.org/c3ref/set_authorizer.html")},
)

INSPIRATION = (
    {"title": "Card catalogues and record drawers", "kind": "other", "by": "",
     "note": "The picture of a room of labelled drawers that you ask for one card at a time. The look comes from that habit; nothing else is copied."},
)

PLEDGE = (
    "Nothing is timed. A slip waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. A wrong Search costs nothing, what you type is kept, and a filed slip stays filed.",
    "Nothing can be deleted. The Archive only reads, and it is rebuilt from the same records every time.",
    "No randomness: the records are fixed, and every slip has been checked by a program to have one right table.",
    "Hints are free and only come when you ask. The answer is three presses away, and the slip still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every state is also written in words.",
)

HOW = (
    "Read the slip. The line that starts with Show says which columns to give and, when it matters, which order.",
    "Write a query in the editor, by typing or with the clause chips, and press Search (or Ctrl or Cmd with Enter).",
    "The Archive shows the table your query finds. If it is the one the slip wants, the slip is stamped and filed.",
    "Your query is also run on a backup archive with the same tables and different rows, so naming particular rows or numbers does not pass.",
    "The free desk lets you explore with nothing to check. Its words still fill the Clause Drawer.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real things behind it",
            "facts": [dict(f) for f in FACTS], "live": [dict(s) for s in LIVE_SOURCES], "inspiration": [dict(i) for i in INSPIRATION],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
