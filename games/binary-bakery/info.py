"""Binary Bakery -- the About page: what the game is, how it works, the real facts behind it (with where they were read) and what it will never do.

Two's Bakery and its customers are invented. The facts below were read from the named Wikipedia pages on the date given and are reworded here, never
copied; the code tables are worked out by the game itself. When About is opened the page also tries to read the binary and ASCII summaries live
(app-4-kit.js) and names the day it did; if that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Binary Bakery is a story: Two's Bakery and everyone who leaves a slip there are invented. The numbers are not: base two, ASCII letter codes "
           "and hex digits work exactly this way.")

LIVE_SOURCES = (
    {"title": "Binary number", "publisher": "Wikipedia", "url": WIKI + "Binary_number", "api": API + "Binary_number"},
    {"title": "ASCII", "publisher": "Wikipedia", "url": WIKI + "ASCII", "api": API + "ASCII"},
)


def _source(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "base-two", "heading": "Two symbols",
     "fact": "The binary numeral system writes numbers in base two, using only two symbols, usually 0 and 1. Each place is worth twice the one to its right.",
     "tie_in": "A tray that is off is a 0, a tray that is on is a 1.", "source": _source("Binary number", "Binary_number")},
    {"id": "leibniz", "heading": "An essay from 1703",
     "fact": "Gottfried Wilhelm Leibniz set out binary arithmetic in his article Explication de l'Arithmetique Binaire, published in 1703. Ways of writing "
             "with two symbols are much older.",
     "tie_in": "The counter is doing sums that have been on paper for over three centuries.", "source": _source("Binary number", "Binary_number")},
    {"id": "boole", "heading": "Logic as algebra",
     "fact": "George Boole's The Laws of Thought (1854) contains what is now called Boolean algebra, which works with two values.",
     "tie_in": "Every switch on the rack is one two-valued choice.", "source": _source("George Boole", "George_Boole")},
    {"id": "ascii", "heading": "Numbers for letters",
     "fact": "ASCII, the American Standard Code for Information Interchange, gives numbers to 128 characters: 95 that print and 33 that control things. "
             "The first 128 code points of Unicode are the same.",
     "tie_in": "A letter cake is one row of eight trays for each letter.", "source": _source("ASCII", "ASCII")},
    {"id": "hex", "heading": "Base sixteen",
     "fact": "Hexadecimal is base sixteen: the digits 0 to 9, then A to F for ten to fifteen.",
     "tie_in": "An icing code is two hex digits.", "source": _source("Hexadecimal", "Hexadecimal")},
    {"id": "nibble", "heading": "Half a byte",
     "fact": "Four bits are called a nibble (or nybble), half of a byte. One hex digit holds exactly one nibble.",
     "tie_in": "Each icing digit gets its own row of four trays.", "source": _source("Nibble", "Nibble")},
)

INSPIRATION = (
    {"title": "Switch panels and lamp rows", "kind": "other", "by": "",
     "note": "Rows of labelled switches that add up to a number, the way they are often used to teach counting in base two."},
)

PLEDGE = (
    "Nothing is timed. No customer leaves, no bun goes stale and there is no streak, energy or daily anything.",
    "Nothing is lost. A wrong ring costs nothing, a served slip stays served and the Bake Book never empties unless you ask it to.",
    "No luck: every slip is written by hand and a program has tried every switch setting to prove it can be filled. Practice queues come from a code.",
    "Hints are free and only come when you ask. The answer is three presses away, and the slip still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every state is also written in words.",
)

HOW = (
    "Take a slip from the order spike. Every chapter and slip is open from the start.",
    "Flip trays on (press a switch, or keys 1 to 8 counted from the right) until the row bakes the number on the slip.",
    "Press Ring the bell (or B). A wrong ring says what the trays bake now and costs nothing.",
    "Served slips fill the Bake Book and the shop front. The last slip of each chapter brings two bakes.",
    "Settings can hide the running total, the binary string and the tray numbers, if you would like a harder counter.",
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real numbers",
            "facts": [dict(f) for f in FACTS], "live": [dict(s) for s in LIVE_SOURCES], "inspiration": [dict(i) for i in INSPIRATION],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
