"""Housing Board -- the five chapters and thirty rounds. The round data is in rounds_1.py to rounds_5.py (written by tools/make_rounds.py and proved
by the tests); this module joins it to the homes and households."""

import homes
import people
import rounds_1
import rounds_2
import rounds_3
import rounds_4
import rounds_5

NEED_TO_OPEN = 4

_CHAPTERS = (
    ("The Small Street", "Three homes, three households. Learn what each member of the board is listening for.", rounds_1),
    ("Waiting Lists", "More households than homes. Someone will wait, so who waits matters.", rounds_2),
    ("Access First", "Step-free homes are few. Spend each one with care.", rounds_3),
    ("Money Is Tight", "The Finance Officer now counts empty homes and spare bedrooms strictly.", rounds_4),
    ("The Whole Estate", "Five homes, eight households, every voice at once.", rounds_5),
)


def build(data, chapter, number):
    """The runtime form of one round's data."""
    households = [dict(people.PEOPLE[h], need=need, months=months) for h, need, months in data["households"]]
    return {"id": "r%02d" % number, "name": data["name"], "chapter": chapter, "homes": [homes.HOMES[h] for h in data["homes"]],
            "households": households, "held": frozenset(data.get("held", ())), "spare": data.get("spare", 0), "best": dict(data["best"]),
            "star": data.get("star", False)}


CHAPTERS = []
BY_ID = {}
ORDER = []
for _i, (_name, _intro, _module) in enumerate(_CHAPTERS):
    _list = []
    for _data in _module.ROUNDS:
        _round = build(_data, _i, len(ORDER) + 1)
        ORDER.append(_round["id"])
        BY_ID[_round["id"]] = _round
        _list.append(_round)
    CHAPTERS.append({"name": _name, "intro": _intro, "rounds": _list})
TOTAL = len(ORDER)


def settled_in(chapter, done):
    return sum(1 for r in CHAPTERS[chapter]["rounds"] if r["id"] in done)


def is_open(chapter, done):
    """The first chapter is always open; each next one opens when four rounds of the one before are settled."""
    return chapter == 0 or (is_open(chapter - 1, done) and settled_in(chapter - 1, done) >= NEED_TO_OPEN)
