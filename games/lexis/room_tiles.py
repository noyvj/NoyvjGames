"""Lexis side room -- sign tiles (R4-PX-17): push signs together to change what the world's things do.

A small grid with a probe, stones, beacons, hull walls and sign tiles. A thing sign with a property sign just
right of it or just below it makes a rule:

    stone / beacon  +  solid   it cannot be walked through
    stone / beacon  +  loose   it can be pushed
    stone / beacon  +  home    standing on it finishes the board

A thing with no rule can be walked over. Signs themselves can always be pushed. The page sends the whole list
of moves and the board is replayed from the start, so nothing but the solved list is ever stored.
tests/test_room_tiles.py solves every board by breadth-first search and proves each needs a rule to change.
"""

from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "tiles", "Sign tiles", None
BLURB = "Slide signs to rewrite what stones and beacons do, then stand on whatever counts as home."

NOUNS = {"R": "r", "B": "b"}
PROPS = {"S": "solid", "L": "loose", "H": "home"}
NAMES = {"r": "stone", "b": "beacon", "R": "sign: stone", "B": "sign: beacon", "S": "sign: solid",
         "L": "sign: loose", "H": "sign: home"}
STEPS = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}
MAX_MOVES = 400

# "#" hull, "@" probe, "r" stone, "b" beacon, capitals are signs (see NOUNS and PROPS).
LEVELS = (
    ("########", "##..H..#", "#..B.#.#", "##..##b#", "#.#..@r#", "#..#...#", "########"),
    ("########", "#.#.#BH#", "#...#..#", "#...r..#", "#RS.#b.#", "#.#@#..#", "########"),
    ("########", "#.#.@#.#", "#.rRS.r#", "#.##.H##", "#..b.B.#", "#......#", "########"),
    ("########", "#...r.b#", "##.B#..#", "#...#..#", "#RSH#..#", "#..@#..#", "########"),
    ("########", "#...##.#", "#B..r..#", "##H.#..#", "#LRS#..#", "#..@#.b#", "########"),
    ("########", "#..H#b##", "#BS.#..#", "#.RS#..#", "#...r..#", "#@.##..#", "########"),
    ("########", "#r.H#b.#", "#.L.#..#", "#...####", "#.RS#.##", "#..@rBS#", "########"),
    ("########", "#.....##", "#...H#.#", "##b..@.#", "#......#", "#...B.##", "########"),
)
IDS = tuple("board%d" % (i + 1) for i in range(len(LEVELS)))


def parse(rows):
    """(walls, probe, things) from a board's rows."""
    walls, things, probe = set(), {}, None
    for y, row in enumerate(rows):
        for x, cell in enumerate(row):
            if cell == "#":
                walls.add((x, y))
            elif cell == "@":
                probe = (x, y)
            elif cell != ".":
                things[(x, y)] = cell
    return walls, probe, things


def rules(things):
    """{(object letter, property word)} made by the signs as they lie now."""
    made = set()
    for (x, y), cell in things.items():
        if cell in NOUNS:
            for beside in ((x + 1, y), (x, y + 1)):
                prop = PROPS.get(things.get(beside))
                if prop:
                    made.add((NOUNS[cell], prop))
    return made


def step(walls, probe, things, direction):
    """(probe, things) after one move; unchanged when the way is blocked."""
    dx, dy = STEPS[direction]
    made = rules(things)

    def pushable(cell):
        return cell in NOUNS or cell in PROPS or (cell, "loose") in made

    target = (probe[0] + dx, probe[1] + dy)
    if target in walls:
        return probe, things
    cell = things.get(target)
    if cell is None:
        return target, things
    if not pushable(cell):
        return (probe, things) if (cell, "solid") in made else (target, things)
    chain, at = [], target
    while at in things and pushable(things[at]):
        chain.append(at)
        at = (at[0] + dx, at[1] + dy)
    if at in walls or at in things:
        return probe, things
    moved = {k: v for k, v in things.items() if k not in chain}
    moved.update({(x + dx, y + dy): things[(x, y)] for x, y in chain})
    return target, moved


def won(probe, things):
    cell = things.get(probe)
    return cell is not None and (cell, "home") in rules(things)


def run(level, moves):
    walls, probe, things = parse(LEVELS[level])
    for move in moves:
        if won(probe, things):
            break
        probe, things = step(walls, probe, things, move)
    return walls, probe, things


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(LEVELS)


def _board(ctx, level, moves):
    walls, probe, things = run(level, moves)
    made = rules(things)
    words = {"r": "stone", "b": "beacon"}
    return {"level": level, "width": len(LEVELS[level][0]), "height": len(LEVELS[level]), "moves": moves,
            "cells": [{"x": x, "y": y, "wall": (x, y) in walls, "probe": (x, y) == probe,
                       "thing": things.get((x, y), ""), "name": NAMES.get(things.get((x, y)), "")}
                      for y in range(len(LEVELS[level])) for x in range(len(LEVELS[level][0]))],
            "rules": sorted("%s is %s" % (words[obj], prop) for obj, prop in made), "won": won(probe, things)}


def view(ctx, level=0, moves=""):
    done = done_ids(ctx, ID)
    return {"levels": [key in done for key in IDS], "board": _board(ctx, level, moves)}


def act(ctx, op, request):
    """op "play" {level, moves: "UDLR..."} -> the board after those moves."""
    level, moves = request.get("level"), request.get("moves", "")
    if op != "play" or type(level) is not int or not 0 <= level < len(LEVELS) or not isinstance(moves, str):
        return None
    moves = "".join(c for c in moves if c in STEPS)[:MAX_MOVES]
    board = _board(ctx, level, moves)
    if board["won"]:
        mark_done(ctx, ID, IDS[level])
    return board
