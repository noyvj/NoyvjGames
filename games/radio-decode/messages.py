"""Radio Decode -- every message of every band in one place, with its raw signal. Pure data lookups; the content is in msgs_b1.py to msgs_b5.py."""

import ciphers
import msgs_b1
import msgs_b2
import msgs_b3
import msgs_b4
import msgs_b5

BAND_MODULES = (msgs_b1, msgs_b2, msgs_b3, msgs_b4, msgs_b5)
BANDS = tuple(m.BAND for m in BAND_MODULES)
OPEN_AT = 6          # a band opens when this many messages of the band before it are decoded


def _collate():
    out = []
    for b, band in enumerate(BANDS):
        for i, item in enumerate(band["messages"]):
            msg = dict(item, band=b, number=i + 1, position=band["positions"][i])
            msg.setdefault("clue", "")
            msg.setdefault("after", "")
            msg.setdefault("key_from", "")
            out.append(msg)
    return tuple(out)


ALL = _collate()
BY_ID = {m["id"]: m for m in ALL}
ORDER = tuple(m["id"] for m in ALL)
TOTAL = len(ALL)


def in_band(band_index):
    return [m for m in ALL if m["band"] == band_index]


def plain_upper(msg):
    return msg["plain"].upper()


def solution_steps(msg):
    """The decoders, in the order a player applies them: the encoding layers backwards."""
    return [(name, dict(setting)) for name, setting in reversed(msg["layers"])]


def encode(msg):
    """-> (kind, raw). kind is "bits", "hex", "morse" (raw is a list of tokens) or "letters" (raw is a string)."""
    text = plain_upper(msg)
    for name, setting in msg["layers"]:
        if name in ciphers.READING:
            return name, ciphers.encode_symbols(name, text)      # a symbol code is always the last layer
        text = ciphers.encode_cipher(name, setting, text)
    return "letters", text


def reading_text(msg):
    """What the player's reading of the symbols should come to (before any cipher step), or "" for a message of plain letters."""
    kind, raw = encode(msg)
    return "" if kind == "letters" else ciphers.decode_symbols(kind, raw)


def band_count(filed, band_index):
    return sum(1 for mid in filed if mid in BY_ID and BY_ID[mid]["band"] == band_index)


def band_open(filed, band_index):
    return 0 <= band_index < len(BANDS) and (band_index == 0 or band_count(filed, band_index - 1) >= OPEN_AT)


def bands_done(filed):
    return sum(1 for b in range(len(BANDS)) if band_count(filed, b) == len(BANDS[b]["messages"]))
