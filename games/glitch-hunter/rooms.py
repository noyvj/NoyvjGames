"""Glitch Hunter -- the 36 test rooms in six chapters. The room data is in rooms_1..3.py (generated, see tools/make_rooms.py)."""

import quirks
import rooms_1
import rooms_2
import rooms_3
import rules

CHAPTERS = (
    ("Doors and Keys", "Who is allowed through, and with what."),
    ("Pushing Boxes", "Where a crate may go."),
    ("Conveyors", "Where the floor takes you."),
    ("Counters", "What the numbers will put up with."),
    ("Order of Things", "What happens first."),
    ("Everything At Once", "Old faults, new company."),
)
PER_CHAPTER = 6

ALL = tuple(rules.Room(d) for d in rooms_1.ROOMS + rooms_2.ROOMS + rooms_3.ROOMS)
BY_ID = {r.id: r for r in ALL}
TOTAL = len(ALL)
FINALE = ALL[-1].id
DECOYS = tuple(r.id for r in ALL if not r.data["glitches"])
TOTAL_GLITCHES = sum(len(r.data["glitches"]) for r in ALL)


def number(room):
    return ALL.index(room) + 1


def chapter_of(room):
    return ALL.index(room) // PER_CHAPTER


def in_chapter(index):
    return ALL[index * PER_CHAPTER:(index + 1) * PER_CHAPTER]


def glitch(room_id, event):
    """The listed glitch, or None."""
    room = BY_ID.get(room_id)
    for entry in room.data["glitches"] if room else ():
        if entry["id"] == event:
            return entry
    return None


def family(entry):
    return quirks.family_of(entry["flag"])
