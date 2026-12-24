"""Shared Station -- the deed table (`deeds.json`): 60 rooms in six rings of ten, one deed each.

The order of the deeds never changes: room i is bit i of a Station Card's lit mask and ring i // 10. A deed is read
only from a game's `achievements_earned` list, which every game on the site writes into its save, so each deed is as
reachable as the achievement behind it."""

import json
from pathlib import Path

TABLE = json.loads((Path(__file__).resolve().parent / "deeds.json").read_text(encoding="utf-8"))
RINGS = tuple(TABLE["rings"])
GAMES = TABLE["games"]
ACCOUNT_GAMES = tuple(TABLE["account_games"])      # games that keep their save only in an account or under a save code
DEEDS = tuple(TABLE["deeds"])
ORDER = tuple(d["id"] for d in DEEDS)
BY_ID = {d["id"]: d for d in DEEDS}
DEED_GAMES = tuple(dict.fromkeys(d["game"] for d in DEEDS))
ROOMS = len(DEEDS)
RING_SIZE = 10
TYPES = ("achievements_count", "achievement_id")


def index(room_id):
    return ORDER.index(room_id)


def number(room_id):
    return index(room_id) + 1


def ring_of(room_id):
    return index(room_id) // RING_SIZE


def ring_rooms(ring):
    return ORDER[ring * RING_SIZE:(ring + 1) * RING_SIZE]


def game_name(deed):
    return GAMES[deed["game"]]


def need(deed):
    return deed["n"] if deed["type"] == "achievements_count" else 1


def have(deed, facts):
    """How far `facts` (game slug -> set of earned achievement ids) has come towards this deed."""
    got = facts.get(deed["game"]) or ()
    if deed["type"] == "achievements_count":
        return min(len(got), deed["n"])
    return 1 if deed["achievement"] in got else 0


def done(deed, facts):
    return have(deed, facts) >= need(deed)


def text(deed):
    """The deed as one sentence."""
    name = game_name(deed)
    if deed["type"] == "achievements_count":
        if deed["n"] == 1:
            return "Earn any achievement in %s." % name
        return "Earn %d achievements in %s." % (deed["n"], name)
    return 'Earn "%s" in %s: %s' % (deed["label"], name, deed["description"])
