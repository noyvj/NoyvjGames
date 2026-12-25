"""Lexis side room -- the mystery message (R4-PX-12): put a short message together from signs you know and
give a friend the code. No free text and no server: the code is just which signs, with a check character.
"""

from compound import all_valid_glyphs, describe_tray, react as react_compound, Tray
from pulse import MAX_NUMBER, say_door, say_lamps
from roomkit import drawn, mark_done

ID, TITLE, NEEDS = "message", "Mystery message", "pulse"
BLURB = "Build a message from signs you know and send a friend the code to puzzle over. No words of your own."

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MAX_LINES, GOAL = 4, 5


def _catalog():
    """(planet, message, meaning) for everything that can be put in a message. The order is part of the code
    format: only add at the end."""
    out = [("pulse", say_lamps(n), "%d lamp%s" % (n, "" if n == 1 else "s")) for n in range(MAX_NUMBER + 1)]
    out += [("pulse", say_door(s), "the door " + s) for s in ("open", "shut")]
    nouns = [(g, react_compound(g, Tray()).tray.items[0].label()) for g in all_valid_glyphs()]
    out += [("compound", g, label) for g, label in nouns]
    for glyph, label in nouns:
        out += [("bridge", "%s p %s" % (glyph, format(n, "04b")), "%d %s" % (n, label)) for n in range(2, 8)]
        out += [("bridge", glyph + " n", "no %s" % label), ("bridge", glyph + " q", "how many %s?" % label)]
    return tuple(out)


CATALOG = _catalog()
NAMES = {"pulse": "Planet 1", "compound": "Planet 2", "bridge": "Planet 3"}


def _check(body):
    return ALPHABET[sum((i + 3) * ALPHABET.index(c) for i, c in enumerate(body)) % len(ALPHABET)]


def encode(indices):
    body = "".join(ALPHABET[i // 32] + ALPHABET[i % 32] for i in indices)
    return "M-" + body + _check(body)


def decode(code):
    """The catalog indices a code names, or None for anything that is not a whole, unaltered code."""
    code = str(code).strip().upper()
    if not code.startswith("M-"):
        return None
    body, check = code[2:-1], code[-1:]
    if not 2 <= len(body) <= 2 * MAX_LINES or len(body) % 2 or any(c not in ALPHABET for c in body + check):
        return None
    if _check(body) != check:
        return None
    found = [ALPHABET.index(body[i]) * 32 + ALPHABET.index(body[i + 1]) for i in range(0, len(body), 2)]
    return found if all(i < len(CATALOG) for i in found) else None


def _words(planet, message):
    if planet == "pulse":
        return [drawn(message[i:i + 4]) for i in range(0, len(message), 4)]
    return [drawn(word) for word in message.split()]


def _line(index):
    planet, message, _meaning = CATALOG[index]
    return {"index": index, "planet": NAMES[planet], "words": _words(planet, message)}


def clean(raw):
    listed = raw.get("done") if isinstance(raw, dict) else None
    done = sorted({c for c in listed if isinstance(c, str) and decode(c) is not None})[:200] \
        if isinstance(listed, list) else []
    return {"done": done} if done else None


def merge(mine, theirs):
    return {"done": sorted(set(mine.get("done", [])) | set(theirs.get("done", [])))[:200]}


def progress(ctx):
    return min(len((ctx.state.rooms.get(ID) or {}).get("done", ())), GOAL), GOAL


def view(ctx):
    """Everything this player may put in a message: only signs of worlds they have made contact with."""
    return {"choices": [_line(i) for i, entry in enumerate(CATALOG) if ctx.state.contact.get(entry[0])],
            "max": MAX_LINES}


def act(ctx, op, request):
    """op "make" {lines: [index]} -> {code, lines}. op "read" {code, reveal?} -> {code, lines} with meanings
    for worlds this player has contacted once they ask to see them."""
    if op == "make":
        lines = request.get("lines")
        if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES or any(
                type(i) is not int or not 0 <= i < len(CATALOG) or not ctx.state.contact.get(CATALOG[i][0]) for i in lines):
            return None
        code = encode(lines)
        mark_done(ctx, ID, code)
        return {"made": code, "lines": [_line(i) for i in lines]}
    if op != "read":
        return None
    found = decode(request.get("code", ""))
    if found is None:
        return {"error": "That is not a whole message code."}
    code = encode(found)
    mark_done(ctx, ID, code)
    lines = [_line(i) for i in found]
    if request.get("reveal"):
        for line, index in zip(lines, found):
            planet, _message, meaning = CATALOG[index]
            line["meaning"] = meaning if ctx.state.contact.get(planet) else "Make contact with that world to read this."
    return {"read": code, "lines": lines}
