"""Short forests: small side runs with their own little boards, apart from the main forest. They move in seasons you
end yourself, so nothing is timed and nothing can be lost."""

import json

from canopy_helpers import _gb_hash
from canopy_journal import grove_add, grove_get, grove_set

# --- R4-PC-5: the Valley Map ------------------------------------------------------------------------------------------
# Twelve patches of one painted valley. Each is a short forest: clear brambles, plant, water, and end the season.
# Grown trees seed the bare soil beside them. A patch is restored when every open cell holds a grown tree.
VALLEY_PATCHES = (
    "Ford Meadow", "Miller's Bank", "Heron Reach", "Charcoal Flat", "Sheep Walk", "Old Orchard",
    "Quarry Lip", "Larch Side", "Bell Wood", "Cold Spring", "High Pasture", "Wren's Crown",
)
VALLEY_ACTIONS = 3  # per season
ROCK, BRAMBLE, SOIL = "rock", "bramble", "soil"
TREE_STAGES = ("sapling", "young", "grown")


def valley_size(patch):
    return (4, 4) if patch < 4 else (5, 4) if patch < 8 else (5, 5)


def valley_board(patch):
    width, height = valley_size(patch)
    cells = []
    for i in range(width * height):
        roll = _gb_hash(505, patch, i) % 100
        cells.append(ROCK if roll < 12 else BRAMBLE if roll < 42 else SOIL)
    return cells


def _neighbours(i, width, height):
    x, y = i % width, i // width
    return [ny * width + nx for nx, ny in ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)) if 0 <= nx < width and 0 <= ny < height]


def valley_done():
    return [n for n in grove_get("valley_done", []) if type(n) is int and 0 <= n < len(VALLEY_PATCHES)]


def _fresh(patch):
    return {"patch": patch, "cells": valley_board(patch), "season": 1, "actions": VALLEY_ACTIONS, "watered": []}


def _valley_run():
    run = grove_get("valley_run", {})
    patch = run.get("patch")
    good = type(patch) is int and 0 <= patch < len(VALLEY_PATCHES) and isinstance(run.get("cells"), list)
    if good:
        width, height = valley_size(patch)
        good = len(run["cells"]) == width * height and all(c in (ROCK, BRAMBLE, SOIL) + TREE_STAGES for c in run["cells"])
    if not good:
        done = valley_done()
        return _fresh(next((n for n in range(len(VALLEY_PATCHES)) if n not in done), 0))
    return {
        "patch": patch, "cells": list(run["cells"]),
        "season": run["season"] if type(run.get("season")) is int and run["season"] > 0 else 1,
        "actions": run["actions"] if type(run.get("actions")) is int and 0 <= run["actions"] <= VALLEY_ACTIONS else VALLEY_ACTIONS,
        "watered": [i for i in run.get("watered", []) if type(i) is int] if isinstance(run.get("watered"), list) else [],
    }


def _restored(cells):
    return all(c in (ROCK, "grown") for c in cells)


def valley_open(patch):
    if type(patch) is not int or not 0 <= patch < len(VALLEY_PATCHES):
        return False
    grove_set("valley_run", _fresh(patch))
    return True


def valley_act(i):
    """One tap does the fitting thing: clear brambles, plant soil, or water a tree that is still growing."""
    run = _valley_run()
    cells = run["cells"]
    if type(i) is not int or not 0 <= i < len(cells) or not run["actions"] or _restored(cells):
        return False
    if cells[i] == BRAMBLE:
        cells[i] = SOIL
    elif cells[i] == SOIL:
        cells[i] = "sapling"
    elif cells[i] in ("sapling", "young") and i not in run["watered"]:
        cells[i] = TREE_STAGES[TREE_STAGES.index(cells[i]) + 1]
        run["watered"].append(i)
    else:
        return False
    run["actions"] -= 1
    grove_set("valley_run", run)
    if _restored(cells):
        grove_add("valley_done", run["patch"])
    return True


def valley_season():
    """Ends the season: trees grow a stage and the grown ones each seed one bare neighbour."""
    run = _valley_run()
    cells = run["cells"]
    if _restored(cells):
        return False
    width, height = valley_size(run["patch"])
    parents = [i for i, c in enumerate(cells) if c == "grown"]
    for i, c in enumerate(cells):
        if c in ("sapling", "young"):
            cells[i] = TREE_STAGES[TREE_STAGES.index(c) + 1]
    for i in parents:
        bare = next((n for n in _neighbours(i, width, height) if cells[n] == SOIL), None)
        if bare is not None:
            cells[bare] = "sapling"
    run.update(season=run["season"] + 1, actions=VALLEY_ACTIONS, watered=[])
    grove_set("valley_run", run)
    if _restored(cells):
        grove_add("valley_done", run["patch"])
    return True


def valley_json():
    run = _valley_run()
    width, height = valley_size(run["patch"])
    done = valley_done()
    return json.dumps(dict(run, width=width, height=height, names=list(VALLEY_PATCHES), done=done,
                           restored=_restored(run["cells"])))
