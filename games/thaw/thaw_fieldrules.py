"""R4-PT: fixed tables and pure rules for the More to do extras (drone wiring, field missions, the station log). No
browser calls and no state."""

# R4-PT-1: the drone fleet. Each upgrade is a wiring puzzle: rotate the tiles until power runs from the left edge of
# the top row to the right edge of the bottom row. Level 1 is 3x3, level 2 is 4x3, level 3 is 4x4.
DRONE_MAX = 6
DRONE_LEVELS = 3
NAME_MAX = 16
BOARDS = {1: (3, 3), 2: (4, 3), 3: (4, 4)}
# A tile's open sides as (up, right, down, left) bits, before rotation.
_SHAPES = {"straight": 0b1010, "bend": 0b0011, "tee": 0b0111}
_UP, _RIGHT, _DOWN, _LEFT = 0, 1, 2, 3


def _mix(seed):
    return (seed * 2654435761 + 12345) % 4294967296


def tile_sides(kind, rotation):
    """The set of open sides of a tile turned `rotation` quarter turns."""
    bits = _SHAPES[kind]
    return {(side + rotation) % 4 for side in range(4) if bits & (1 << side)}


def wiring_board(seed, width, height):
    """(kinds, start rotations): a path is laid from the top left to the bottom right, spare tiles fill the rest and
    every tile is turned at random, so the board can always be solved and never starts solved."""
    seed = _mix(seed + 3)
    path, x, y = [(0, 0)], 0, 0
    while (x, y) != (width - 1, height - 1):
        seed = _mix(seed)
        if x < width - 1 and (y == height - 1 or (seed >> 16) % 2):
            x += 1
        else:
            y += 1
        path.append((x, y))
    kinds = []
    for index in range(width * height):
        seed = _mix(seed)
        kinds.append(("straight", "bend", "tee")[(seed >> 14) % 3])
    for step, (cx, cy) in enumerate(path):
        came = _LEFT if step == 0 else (_LEFT if path[step - 1][0] < cx else _UP)
        goes = _RIGHT if step == len(path) - 1 else (_RIGHT if path[step + 1][0] > cx else _DOWN)
        kinds[cy * width + cx] = "straight" if (came - goes) % 4 == 2 else "bend"
    start, extra = [], 0
    while True:
        rotations = []
        for index in range(width * height):
            seed = _mix(seed + extra)
            rotations.append((seed >> 12) % 4)
        if not wired(kinds, rotations, width, height):
            return kinds, rotations
        extra += 1


def lit_tiles(kinds, rotations, width, height):
    """The tiles power reaches from the left edge of the top left tile."""
    lit, todo = set(), []
    if _LEFT in tile_sides(kinds[0], rotations[0]):
        lit.add(0)
        todo.append(0)
    while todo:
        index = todo.pop()
        x, y = index % width, index // width
        for side in tile_sides(kinds[index], rotations[index]):
            nx, ny = x + (0, 1, 0, -1)[side], y + (-1, 0, 1, 0)[side]
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            other = ny * width + nx
            if other not in lit and (side + 2) % 4 in tile_sides(kinds[other], rotations[other]):
                lit.add(other)
                todo.append(other)
    return lit


def wired(kinds, rotations, width, height):
    last = width * height - 1
    return last in lit_tiles(kinds, rotations, width, height) and _RIGHT in tile_sides(kinds[last], rotations[last])


def _whole(value, top=10**7):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= top


def clean_store(data):
    """The browser record behind the extras, with anything unexpected replaced by its empty form."""
    data = data if isinstance(data, dict) else {}
    drones = [
        {"name": d["name"][:NAME_MAX], "level": d["level"]}
        for d in (data.get("drones") if isinstance(data.get("drones"), list) else [])[:DRONE_MAX]
        if isinstance(d, dict) and isinstance(d.get("name"), str) and _whole(d.get("level"), DRONE_LEVELS)
    ]
    return {"drones": drones}
