"""Radio Decode -- the About page: what the game is, how it works, the real codes it uses (with where they were read), and what it will never do.

Cold Harbour Post, Wren and Marta are invented. The codes are real. The facts below were read from the named Wikipedia pages on the date given and are
reworded here, never copied; the letter tables are the game's own copy of the standard codes. When About is opened the page also tries to read the ASCII
and Morse code summaries live (app-5-kit.js) and names the day it did; if that fails these notes stand, with their own date."""

import ciphers

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"

FRAMING = ("Radio Decode is a story: Cold Harbour Post, Wren and Marta are invented, and nobody is really calling. The codes are real ones, much older "
           "and simpler than anything that protects a message today: they are puzzles here, not security.")

LIVE_SOURCES = (
    {"title": "ASCII", "publisher": "Wikipedia", "url": WIKI + "ASCII", "api": API + "ASCII"},
    {"title": "Morse code", "publisher": "Wikipedia", "url": WIKI + "Morse_code", "api": API + "Morse_code"},
)


def _source(title, page):
    return {"title": title, "publisher": "Wikipedia", "url": WIKI + page, "date_read": DATE_READ}


FACTS = (
    {"id": "ascii", "heading": "Numbers for letters",
     "fact": "ASCII, the American Standard Code for Information Interchange, gives numbers to 128 characters: 95 that print and 33 that control things. "
             "The first 128 code points of Unicode, which computers use now, are the same.",
     "tie_in": "Bits and hex are two ways of writing those numbers down.", "source": _source("ASCII", "ASCII")},
    {"id": "morse", "heading": "Dots and dashes",
     "fact": "Morse code sends text as sequences of two signal lengths, dots and dashes. It is named after Samuel Morse, one of several people who "
             "developed it; most of the international letters come from Friedrich Gerke's later revision.",
     "tie_in": "When the voice breaks up on the ridge, Wren taps instead.", "source": _source("Morse code", "Morse_code")},
    {"id": "caesar", "heading": "The shift wheel",
     "fact": "A Caesar cipher replaces each letter with the one a fixed number of places along the alphabet. It is named after Julius Caesar, who used "
             "it in private letters.",
     "tie_in": "The shift wheel turns it back.", "source": _source("Caesar cipher", "Caesar_cipher")},
    {"id": "atbash", "heading": "The mirror alphabet",
     "fact": "Atbash, which swaps the first letter with the last, the second with the last but one and so on, was first used for the Hebrew alphabet and "
             "can be applied to any alphabet with a fixed order.",
     "tie_in": "The mirror decoder is Atbash.", "source": _source("Atbash", "Atbash")},
    {"id": "rail", "heading": "A fence of letters",
     "fact": "The rail fence cipher only reorders letters. It takes its name from writing them zigzag along the rails of an imagined fence.",
     "tie_in": "Two rails here: that is why the spaces wander.", "source": _source("Rail fence cipher", "Rail_fence_cipher")},
    {"id": "vigenere", "heading": "A key word",
     "fact": "The Vigenere cipher shifts each letter by a different amount, set by the letters of a key word, as if several Caesar ciphers took turns.",
     "tie_in": "The Long Call is keyed with words from earlier nights.", "source": _source("Vigenere cipher", "Vigen%C3%A8re_cipher")},
)

INSPIRATION = (
    {"title": "Numbers stations", "kind": "other", "by": "",
     "note": "Shortwave stations that read out groups of numbers. The idea of an unexplained voice on a quiet band comes from them; nothing else does."},
    {"title": "Puzzle cryptograms", "kind": "other", "by": "",
     "note": "The newspaper habit of working out a coded sentence letter by letter."},
)

PLEDGE = (
    "Nothing is timed. The band never moves by itself, a message waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. A wrong try costs nothing, your readings are kept, and a filed message stays filed.",
    "No randomness: the static is worked out from where the knob is, and every message has been checked by a program to decode back to its words.",
    "Hints are free and only come when you ask. The answer is one press away, and the message still counts.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every state is also written in words.",
)

HOW = (
    "Turn the knob (drag the slider, use the buttons or press , and .) until the trace comes clean. The signal then goes to the decoder bench.",
    "Choose a decoder for Step 1. Some calls were coded twice: choose a Step 2 for those.",
    "For bits, hex and Morse you do the reading: pick a symbol, then press its letter in the table or type it. For the other decoders you set them and watch.",
    "When the result reads as a message, press File it. It goes in the Logbook with its raw signal beside it.",
    "Night Band is open at the start. Each later band opens when six messages of the one before are decoded.",
)


def tables():
    letters = []
    for c in ciphers.ALPHABET:
        letters.append([c, str(ord(c)), format(ord(c), "02X"), format(ord(c), "08b")])
    morse = [[c, code] for c, code in ciphers.MORSE.items()]
    return {"ascii_head": ["Letter", "Number", "Hex", "Bits"], "ascii": letters, "morse_head": ["Character", "Code"], "morse": morse}


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real codes",
            "facts": [dict(f) for f in FACTS], "live": [dict(s) for s in LIVE_SOURCES], "tables": tables(),
            "inspiration": [dict(i) for i in INSPIRATION], "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
