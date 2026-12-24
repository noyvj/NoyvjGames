"""Last Line -- the data files (towers.json, enemies.json), loaded once and checked, so a bad edit fails with a plain message."""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOWER_NUMBERS = ("cost", "damage", "cooldown", "range")
TOWER_EXTRAS = ("splash", "slow", "slow_ticks")
ENEMY_NUMBERS = ("hp", "speed", "gold", "leak", "armour")
SHAPES = ("circle", "triangle", "square", "diamond")


def read_json(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as handle:
        return json.load(handle)


def _number(row, key, where, low=0):
    value = row.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError("%s: %s must be a whole number of at least %d" % (where, key, low))
    return value


def check_towers(data):
    out = {}
    for row in data["towers"]:
        where = "tower %r" % row.get("id")
        if not row.get("id") or row["id"] in out or not row.get("name") or len(row.get("letter", "")) != 1 or not row.get("levels"):
            raise ValueError(where + ": needs a new id, a name, a one-letter letter and levels")
        for level in row["levels"]:
            for key in TOWER_NUMBERS:
                _number(level, key, where, 1)
            for key in TOWER_EXTRAS:
                if key in level:
                    _number(level, key, where)
            if level.get("slow", 0) > 90:
                raise ValueError(where + ": a slow above 90 percent would stop enemies")
        out[row["id"]] = row
    if not out:
        raise ValueError("towers.json has no towers")
    return out


def check_enemies(data):
    out = {}
    for row in data["enemies"]:
        where = "enemy %r" % row.get("id")
        if not row.get("id") or row["id"] in out or not row.get("name") or len(row.get("letter", "")) != 1 or row.get("shape") not in SHAPES:
            raise ValueError(where + ": needs a new id, a name, a one-letter letter and a shape")
        for key in ENEMY_NUMBERS:
            _number(row, key, where, 1 if key in ("hp", "speed", "leak") else 0)
        out[row["id"]] = row
    if not out:
        raise ValueError("enemies.json has no enemies")
    return out


TOWERS = check_towers(read_json("towers.json"))
ENEMIES = check_enemies(read_json("enemies.json"))
