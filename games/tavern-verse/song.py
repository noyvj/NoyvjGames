"""Fitting lines into a song's shape, with no DOM. A level has `lines` ({"text", "beats", "rhyme"}) written in their true order, so the shape is read
from that order: each place has a number of beats and a rhyme letter. `slots` holds the line in each place, or None. A note is ["before", a, b],
["next", a, b] or ["at", a, place]."""

import itertools
import re

LETTERS = "ABCDEFGH"
STOPS = ".!?"


def shape(level):
    """(beats, rhyme letter) for each place."""
    seen = []
    out = []
    for line in level["lines"]:
        if line["rhyme"] not in seen:
            seen.append(line["rhyme"])
        out.append((line["beats"], LETTERS[seen.index(line["rhyme"])]))
    return out


def ends_sentence(line):
    return line["text"].rstrip()[-1] in STOPS


def capital(line):
    return line["text"][0].isupper()


def flows(level, a, b):
    """May line b follow line a: a new sentence after a stop, carrying straight on otherwise."""
    return capital(level["lines"][b]) == ends_sentence(level["lines"][a])


def problems(level, slots, place):
    """What is wrong with the line at this place: a list from "beats", "rhyme" and "flow"."""
    at = slots[place]
    if at is None:
        return []
    lines, want = level["lines"], shape(level)
    line, out = lines[at], []
    if line["beats"] != want[place][0]:
        out.append("beats")
    for other, there in enumerate(slots):
        if there is not None and other != place and (want[other][1] == want[place][1]) != (lines[there]["rhyme"] == line["rhyme"]):
            out.append("rhyme")
            break
    if (place == 0 and not capital(line)) or (place == len(slots) - 1 and not ends_sentence(line)) \
            or (place and slots[place - 1] is not None and not flows(level, slots[place - 1], at)) \
            or (place + 1 < len(slots) and slots[place + 1] is not None and not flows(level, at, slots[place + 1])):
        out.append("flow")
    return out


def note_holds(level, slots, note):
    """True or False once the lines the note needs are placed, None while it is still open."""
    kind, a = note[0], note[1]
    if a not in slots:
        return None
    if kind == "at":
        return slots.index(a) == note[2]
    if note[2] not in slots:
        return None
    gap = slots.index(note[2]) - slots.index(a)
    return gap > 0 if kind == "before" else gap == 1


def fits(level, slots, notes=None):
    """A full arrangement that keeps the shape, the flow and every note."""
    notes = level["notes"] if notes is None else notes
    return None not in slots and not any(problems(level, slots, p) for p in range(len(slots))) and all(note_holds(level, slots, n) for n in notes)


def solutions(level, notes=None, limit=2):
    notes = level["notes"] if notes is None else notes
    lines, want = level["lines"], shape(level)
    n = len(lines)
    choices = [[i for i in range(n) if lines[i]["beats"] == want[p][0]] for p in range(n)]
    out = []
    for slots in itertools.product(*choices):
        slots = list(slots)
        if len(set(slots)) == n and fits(level, slots, notes):
            out.append(slots)
            if len(out) >= limit:
                break
    return out


def key_word(level, index):
    """A word that appears in this line and no other, to name it by."""
    def words(line):
        return re.findall(r"[A-Za-z']+", line["text"])
    elsewhere = {w.lower() for i, line in enumerate(level["lines"]) if i != index for w in words(line)}
    own = [w for w in words(level["lines"][index]) if w.lower() not in elsewhere and len(w) > 2]
    if not own:
        own = [w for w in words(level["lines"][index]) if w.lower() not in elsewhere] or words(level["lines"][index])
    return max(own, key=len).lower()


def note_words(level, note):
    def name(i):
        return "the line with \u201c%s\u201d" % key_word(level, i)
    kind = note[0]
    first = name(note[1])
    first = first[0].upper() + first[1:]
    if kind == "at":
        return "%s is line %d of the song." % (first, note[2] + 1)
    if kind == "before":
        return "%s comes somewhere before %s." % (first, name(note[2]))
    return "%s is followed at once by %s." % (first, name(note[2]))
