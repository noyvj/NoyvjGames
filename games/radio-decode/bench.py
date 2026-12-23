"""Radio Decode -- the decoder bench: what the player's chosen decoders and reading make of a captured signal.

A bench is {"steps": [[name, setting], ...] (at most two), "read": a string with one letter or "_" per symbol}. Nothing here judges or counts; it only
produces text, so the screen always shows exactly what the player's setting gives."""

import ciphers
import messages

UNREAD = "_"          # in the saved reading
GAP = "·"             # in the output, for a symbol not read yet


def blank(msg):
    kind, raw = messages.encode(msg)
    return {"steps": [], "read": UNREAD * len(raw) if kind != "letters" else ""}


def solved(msg):
    """The bench as it stands once a message is filed: the right decoders and the whole reading."""
    out = blank(msg)
    out["steps"] = [[name, setting] for name, setting in messages.solution_steps(msg)]
    text = messages.reading_text(msg)
    out["read"] = "".join(c if c in ciphers.ALPHABET else UNREAD for c in text)
    return out


def readable_index(msg):
    """The symbol positions the player reads (the rest, spaces and punctuation, are shown as they are)."""
    text = messages.reading_text(msg)
    return [i for i, c in enumerate(text) if c in ciphers.ALPHABET]


def fits(kind, slot, name):
    """Can this decoder work on what it is given? Slot 0 gets the raw signal (`kind`); slot 1 gets letters."""
    if slot == 0 and kind != "letters":
        return name == kind
    return name in ciphers.CIPHERS


def reading_string(msg, read):
    """The player's reading as text: fixed characters filled in, unread symbols as dots."""
    text = messages.reading_text(msg)
    out = []
    for i, c in enumerate(text):
        if c not in ciphers.ALPHABET:
            out.append(c)
        else:
            out.append(read[i] if i < len(read) and read[i] != UNREAD else GAP)
    return "".join(out)


def output(msg, bench):
    """-> (text, note). `text` is what the chosen decoders give ("" when there is nothing to show yet); `note` says why in words."""
    kind, raw = messages.encode(msg)
    steps = bench["steps"]
    if not steps:
        return "", "Choose a decoder for this signal."
    first, setting = steps[0]
    if not fits(kind, 0, first):
        return "", "That decoder cannot read these symbols."
    text = reading_string(msg, bench["read"]) if kind != "letters" else ciphers.decode_cipher(first, setting, raw)
    for name, setting in steps[1:]:
        if not fits(kind, 1, name):
            return "", "The second step needs a decoder that works on letters."
        text = ciphers.decode_cipher(name, setting, text)
    return text, ""


def matches(msg, text):
    return GAP not in text and ciphers.letters_only(text) == ciphers.letters_only(msg["plain"])
