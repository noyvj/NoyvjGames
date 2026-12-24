"""Last Line -- the campaign: twelve gardens from levels.json, each with a fixed code, its own purse and an authored list of waves. Every level
and every wave is deterministic, so three stars never needs luck (tools/bot.py finds a plan and the tests replay it)."""

import waves
from content import ENEMIES, read_json


def check_levels(data):
    seen = set()
    for n, row in enumerate(data["levels"], 1):
        where = "level %d (%r)" % (n, row.get("id"))
        if not row.get("id") or row["id"] in seen or not row.get("name") or not row.get("blurb") or not row.get("seed"):
            raise ValueError(where + ": needs a new id, a name, a blurb and a seed")
        seen.add(row["id"])
        if (n % 5 == 0) != (row.get("kind") in ("mechanic", "mode")):
            raise ValueError(where + ": every fifth level, and only those, brings something new")
        if not row.get("waves") or min(row.get("gold", 0), row.get("lives", 0)) < 1:
            raise ValueError(where + ": needs gold, lives and waves")
        for wave in row["waves"]:
            if not wave or any(len(g) != 3 or g[0] not in ENEMIES or g[1] < 1 or g[2] < 1 for g in wave):
                raise ValueError(where + ": a wave is a list of [enemy, count, gap]")
    return data


DATA = check_levels(read_json("levels.json"))
LEVELS = DATA["levels"]
BY_ID = {row["id"]: row for row in LEVELS}
ORDER = [row["id"] for row in LEVELS]
MAX_STARS = 3 * len(LEVELS)


def wave_list(level):
    """The authored waves in the simulator's shape. Groups overlap a little: each starts while the one before is still arriving."""
    base, step = level["hp"]
    out = []
    for i, wave in enumerate(level["waves"]):
        groups, delay = [], 0
        for kind, count, gap in wave:
            groups.append({"kind": kind, "count": count, "gap": gap, "delay": delay})
            delay += 15 + count * gap // 2
        out.append({"groups": groups, "hp": base + step * i, "bonus": waves.wave_bonus(i + 1)})
    return out


def stars_for(lives, max_lives):
    """Three: nothing got through. Two: at least half the lives are left. One: the garden held."""
    if lives <= 0:
        return 0
    if lives >= max_lives:
        return 3
    return 2 if lives * 2 >= max_lives else 1
