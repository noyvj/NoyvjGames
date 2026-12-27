"""Margin Cipher: a note written in the margin of the ledger, with its key hidden in another book. The rules module shared/workshop_core.py
drives; no DOM, no clock, no luck.

A board is {"word": place of the chosen word on the book page or null, "shift": 0 to 25, "tries": keys tried}. The ciphers are cipher.py."""

import cipher
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "note", "notes"
REWARD_TITLE, REWARD_TITLE_ONE = "Margin notes read", "New margin note"
BEST_WORDS = "with the first key you try"
HOW = {
    "shift": "Every letter was moved the same number of places along the alphabet.",
    "word": "A key word was added letter by letter: the first letter of the note moved by the first letter of the key (a is 0, b is 1), and so on round again.",
    "alphabet": "The letters were swapped for a new alphabet that starts with the key word and goes on with the letters left over.",
    "lock": "Two locks: a key word added letter by letter, and then one more number added to every letter.",
}

LABELS = {
    "first_solve": "First Margin", "five_solves": "Quiet Reader", "one_chapter": "A Whole Notebook", "half_way": "Halfway through the Margins",
    "all_solved": "Reader of Every Hand", "own_hands": "Unprompted", "second_opinion": "Second Opinion", "best_one": "Read the Riddle",
    "best_ten": "Ten at First Sight", "best_all": "Never a Wrong Key",
}
ABOUT = {
    "framing": "Someone wrote private notes in the margins of the old ledger, and hid each key in another book on the shelf. Read the riddle under "
               "the title, find the key in the book and read the note. The books and their writers are invented.",
    "how": [
        "The line under the title says where the key is hidden. Read the book page with it in mind.",
        "Tap the key word on the page (or set the number), then press Read the note. Trying a key costs nothing.",
        "Each chapter uses its own cipher, described above the note.",
        "Finding it with the first key you try is the best result; Clear sets the count back if you want another go.",
        "Keys: U undoes, C clears, N goes to the next note, H asks for a suggestion. Where the key is a word, every word on the page is a button.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: trying a key is free.", "No luck: every note is proved to read with one key only.",
               "Every note is open from the start."],
}


def start(level):
    return {"word": None, "shift": 0, "tries": 0}


def _text(level, work):
    return cipher.read_with(level, work["word"], work["shift"])


def solved(level, work):
    return work["tries"] > 0 and _text(level, work) == level["plain"]


def score(level, work):
    return work["tries"]


def par(level):
    return 1


def score_words(level, work):
    return "Keys tried on this note: %d." % work["tries"]


def _valid(level, word, shift):
    count = len(cipher.page_words(level["page"]))
    method = level["method"]
    if method in cipher.USES_WORD:
        if word is None or not 0 <= word < count:
            return False
    elif word is not None:
        return False
    if method == "shift":
        return 1 <= shift <= 25
    if method == "lock":
        return 0 <= shift <= 25
    return shift == 0


def _key_words(level, word, shift):
    words = cipher.page_words(level["page"])
    parts = []
    if level["method"] in cipher.USES_WORD:
        parts.append("the word “%s”" % cipher.letters(words[word]))
    if level["method"] in cipher.USES_SHIFT:
        parts.append("the number %d" % shift)
    return " and ".join(parts)


def move(level, work, request):
    if request.get("do") != "try":
        return None, "There is no such move."
    word, shift = request.get("word"), request.get("shift", 0)
    if (word is not None and type(word) is not int) or type(shift) is not int or not _valid(level, word, shift):
        return None, "Choose a key first."
    if work["tries"] and work["word"] == word and work["shift"] == shift:
        return None, "The note is already read with that key."
    new = {"word": word, "shift": shift, "tries": work["tries"] + 1}
    return new, "Read with %s." % _key_words(level, word, shift)


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"word", "shift", "tries"} or type(data["shift"]) is not int or type(data["tries"]) is not int \
            or (data["word"] is not None and type(data["word"]) is not int):
        return None
    word, shift, tries = data["word"], data["shift"], data["tries"]
    if not 0 <= tries <= 10 ** 9:
        return None
    if tries == 0:
        return start(level) if word is None and shift == 0 else None
    return {"word": word, "shift": shift, "tries": tries} if _valid(level, word, shift) else None


def _answer_key(level):
    word = None
    if level["method"] in cipher.USES_WORD:
        word = next(i for i, w in enumerate(cipher.page_words(level["page"])) if cipher.letters(w) == level["key"])
    return word, level["shift"]


def answer(level, work):
    word, shift = _answer_key(level)
    return {"word": word, "shift": shift, "tries": work["tries"] + 1}


def hint(level, work):
    word, shift = _answer_key(level)
    line = level["clue_line"]
    return {"nudge": "Read the line under the title again, then look for it in the book. " + HOW[level["method"]],
            "hint": "The answer to the riddle is on line %d of the page." % (line + 1),
            "answer": "Use %s." % _key_words(level, word, shift), "marks": {"line": line}}


def status(level, work):
    if solved(level, work):
        return "The note reads plainly."
    if work["tries"]:
        return "That key gives nonsense. Try another."
    return "Find the key in the book, then read the note with it."


def board(level, work, marks):
    return {"method": level["method"], "how": HOW[level["method"]], "cipher": level["cipher"], "title": level["title"], "page": level["page"],
            "word": work["word"], "shift": work["shift"], "reading": _text(level, work) if work["tries"] else "", "marks": marks}
