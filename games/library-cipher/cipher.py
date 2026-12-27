"""The margin notes' ciphers, with no DOM. Letters change; spaces and punctuation stay. A key is a word, a number, or both.

Methods: "shift" (every letter moved by one number), "word" (each letter moved by the next letter of a key word, a = 0), "alphabet" (a swapped
alphabet that starts with the key word), "lock" (a key word, then one more number on top)."""

import re

ALPHABET = "abcdefghijklmnopqrstuvwxyz"
METHODS = ("shift", "word", "alphabet", "lock")
USES_WORD = ("word", "alphabet", "lock")
USES_SHIFT = ("shift", "lock")


def letters(word):
    return "".join(ch for ch in word.lower() if ch in ALPHABET)


def page_words(lines):
    """Every word on a book page, in reading order. A key is picked by its place in this list."""
    return [w for line in lines for w in re.findall(r"[A-Za-z']+", line)]


def swapped(key):
    """The cipher alphabet that starts with the key word's letters and goes on with the rest."""
    head = "".join(dict.fromkeys(letters(key)))
    return head + "".join(ch for ch in ALPHABET if ch not in head)


def _run(text, method, key, shift, sign):
    key = letters(key)
    table = swapped(key) if method == "alphabet" else ""
    out, n = [], 0
    for ch in text:
        low = ch.lower()
        if low not in ALPHABET:
            out.append(ch)
            continue
        if method == "alphabet":
            new = table[ALPHABET.index(low)] if sign > 0 else ALPHABET[table.index(low)]
        else:
            step = shift if method in USES_SHIFT else 0
            if method in ("word", "lock") and key:
                step += ALPHABET.index(key[n % len(key)])
            new = ALPHABET[(ALPHABET.index(low) + sign * step) % 26]
        n += 1
        out.append(new.upper() if ch != low else new)
    return "".join(out)


def encode(text, method, key="", shift=0):
    return _run(text, method, key, shift, 1)


def decode(text, method, key="", shift=0):
    return _run(text, method, key, shift, -1)


def settings(method, lines):
    """Every (word index, shift) a player can try on a page."""
    count = len(page_words(lines))
    words = range(count) if method in USES_WORD else [None]
    shifts = range(1, 26) if method == "shift" else range(26) if method == "lock" else [0]
    return [(w, s) for w in words for s in shifts]


def read_with(level, word, shift):
    words = page_words(level["page"])
    key = words[word] if word is not None and 0 <= word < len(words) else ""
    return decode(level["cipher"], level["method"], key, shift)
