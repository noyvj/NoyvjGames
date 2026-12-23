"""Radio Decode -- the bench as the page draws it: the signal tiles, the decoder choices, the helper for each decoder and the output line."""

import bench as benches
import ciphers
import messages
import render
import toolkit

BIT_VALUES = (128, 64, 32, 16, 8, 4, 2, 1)
KIND_WORDS = {"bits": "Ones and zeros", "hex": "Hex pairs", "morse": "Dots and dashes", "letters": "Letters"}


def symbol_help(kind, token):
    """The helper line for one symbol: the sum, never the letter (that is read from the table)."""
    if kind == "bits":
        parts = [str(v) for v, bit in zip(BIT_VALUES, token) if bit == "1"]
        return "%s is %s = %d" % (token, " + ".join(parts) or "0", int(token, 2))
    if kind == "hex":
        return "%s is %d x 16 + %d = %d" % (token, int(token[0], 16), int(token[1], 16), int(token, 16))
    return "%s is %s" % (token, " ".join("dot" if c == "." else "dash" for c in token))


def table(kind):
    """The letter table for a reading decoder: every letter with its code."""
    out = []
    for c in ciphers.ALPHABET:
        code = ciphers.encode_symbols(kind, c)[0]
        out.append({"letter": c, "code": code, "value": "" if kind == "morse" else str(ord(c))})
    return out


def words(msg, read):
    """The signal as words of tiles. A space in the message is a gap between words; punctuation is shown as it is."""
    kind, raw = messages.encode(msg)
    text = messages.reading_text(msg)
    out, word = [], []
    for i, (token, c) in enumerate(zip(raw, text)):
        if c == " ":
            out.append(word)
            word = []
            continue
        fixed = c not in ciphers.ALPHABET
        word.append({"i": i, "code": token, "fixed": fixed, "read": c if fixed else ("" if read[i] == benches.UNREAD else read[i]),
                     "help": "" if fixed else symbol_help(kind, token)})
    out.append(word)
    return [w for w in out if w]


def setting_for(steps, slot):
    name, setting = steps[slot]
    return {"slot": slot, "name": name, "shift": setting.get("shift", 0), "key": setting.get("key", ""),
            "wheel": render.wheel_svg(setting.get("shift", 0)) if name == "shift" else ""}


def helpers(msg, steps, read):
    """For each chosen cipher step, something to look at while setting it."""
    kind, raw = messages.encode(msg)
    out = []
    given = benches.reading_string(msg, read) if kind != "letters" else raw
    start = 0 if kind == "letters" else 1
    if kind != "letters" and steps and steps[0][0] != kind:
        return out
    for slot in range(start, len(steps)):
        name, setting = steps[slot]
        entry = {"slot": slot, "name": name, "lines": []}
        if name == "mirror":
            entry["lines"] = [" ".join(ciphers.ALPHABET[:13]), " ".join(ciphers.mirror(ciphers.ALPHABET[:13]))]
        elif name == "rail":
            half = (len(given) + 1) // 2
            entry["lines"] = ["Top rail: " + given[:half].replace(" ", "_"), "Bottom rail: " + given[half:].replace(" ", "_")]
        elif name == "keyword":
            letters = [c for c in given if c in ciphers.ALPHABET][:16]
            key = [ciphers.ALPHABET[s] for s in ciphers.key_shifts(setting.get("key", ""))]
            if key:
                entry["lines"] = ["Signal: " + " ".join(letters), "Key:    " + " ".join(key[i % len(key)] for i in range(len(letters)))]
        out.append(entry)
        given = ciphers.decode_cipher(name, setting, given)
    return out


def view(msg, bench, filed):
    kind, raw = messages.encode(msg)
    steps = bench["steps"]
    text, note = benches.output(msg, bench)
    reading = kind != "letters" and bool(steps) and steps[0][0] == kind
    return {
        "id": msg["id"], "title": msg["title"], "clue": msg["clue"], "kind": kind, "kind_words": KIND_WORDS[kind],
        "raw": raw if kind == "letters" else "", "words": words(msg, bench["read"]) if kind != "letters" else [],
        "reading": reading, "table": table(kind) if reading else [],
        "steps": [setting_for(steps, i) for i in range(len(steps))],
        "choices": [{"id": d, "name": toolkit.name_of(d), "first": benches.fits(kind, 0, d) or (kind != "letters" and d in ciphers.READING),
                     "second": benches.fits(kind, 1, d)} for d in ciphers.DECODERS],
        "how": [toolkit.name_of(n) + ": " + toolkit.line_of(n) for n, _s in steps],
        "helpers": helpers(msg, steps, bench["read"]), "output": text, "note": note, "filed": filed,
        "log": msg["plain"] if filed else "", "after": msg["after"] if filed else "",
    }
