"""The About page: what the game is, how it works, the real commands it imitates and what it will never do. The ship Anselm, its computer and its
crew are invented. The notes on ls, grep and cat were read from the named pages on the date given and are reworded here; the page also tries to read
the summaries live when About is opened."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Terminal Logs is fiction: the survey ship Anselm, her computer ORRERY-7 and everyone aboard are invented. It is a quiet story about "
           "small decisions, told only through files and the commands you run.")


def _source(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "ls", "heading": "list is modelled on ls", "fact": "ls is a shell command for listing files. It began on Unix and was later written into "
     "the POSIX and Single UNIX Specification standards.", "tie_in": "The list command here shows one directory at a time.", "source": _source("ls", "Ls")},
    {"id": "grep", "heading": "search is modelled on grep", "fact": "grep searches text for lines that match a pattern. Its name comes from the ed "
     "editor command g/re/p.", "tie_in": "The search command here only takes a word you have already met.", "source": _source("grep", "Grep")},
    {"id": "cat", "heading": "read is modelled on cat", "fact": "cat writes the content of a file to the screen. The name is short for catenate, a "
     "form of concatenate.", "tie_in": "The read command here prints a whole file.", "source": _source("cat (Unix)", "Cat_(Unix)")},
)

LIVE_SOURCES = tuple({"title": f["source"]["title"], "publisher": "Wikipedia", "url": f["source"]["url"],
                      "api": API + f["source"]["url"].rsplit("/", 1)[1]} for f in FACTS)

HOW = (
    "Press a command, or type it. list shows a directory, read opens a file, search finds a word you have met.",
    "Locked doors open with codes written somewhere aboard. unlock them once you have read the code.",
    "Read a script in /bin before you run it. Most ask you to choose. To choose differently, rewind.",
    "When a file tells you what a message does, you can send it. That ends this run. There are five endings.",
    "Rewind to any earlier step, as often as you like. Files you have read and endings you have seen are kept for good.",
)

PLEDGE = (
    "Nothing is timed. Nothing is lost. There is no luck.",
    "Hints are free and only open when you ask.",
    "No ads inside the terminal, no streaks to keep, nothing to buy.",
)


def view():
    return {"framing": FRAMING, "how": list(HOW), "facts": [dict(f) for f in FACTS], "pledge": list(PLEDGE),
            "live": [dict(s) for s in LIVE_SOURCES], "date_read": DATE_READ}
