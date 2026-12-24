"""Water Works -- where things sit on the map (viewBox 400 x 300). Worked out from a valley's shape, so no valley needs hand-placed points."""

W, H = 400, 300
RIVER_Y = 158
NODE_NAMES = {"spring": "Spring", "f1": "Upper fork", "f2": "Lower fork", "j": "Side pool", "marsh": "Reed marsh", "town": "Town", "farm": "Farm",
              "farm2": "Low farm"}


def name_of(valley, node):
    if node == "end":
        return "Village" if "down" in valley["needs"] else "River flows on"
    return NODE_NAMES[node]


def river(valley):
    """The river's own points, from the spring down."""
    out = [valley["order"][0]]
    while valley["next"].get(out[-1]):
        out.append(valley["next"][out[-1]])
    return out


def places(valley):
    """{node: (x, y)} for every river point, side pool and place that takes water."""
    line = river(valley)
    step = 340 / (len(line) - 1)
    at = {node: (30 + step * i, RIVER_Y + (0 if node in ("spring", "end") else (-9 if i % 2 else 9))) for i, node in enumerate(line)}
    side = [n for n in valley["order"] if n not in at]
    for node in side:
        start = next(c[1] for c in valley["channels"] if c[2] == node)
        at[node] = (at[start][0] + min(55, step * 0.5), 98)
    sinks = []
    for _cid, _start, to, _cap, _cost in valley["channels"]:
        if to not in at and to not in sinks:
            sinks.append(to)
    top, bottom = [], []
    for node in sinks:
        sources = [c[1] for c in valley["channels"] if c[2] == node]
        above = node == "town" or any(s in side for s in sources)
        x = sum(at[s][0] for s in sources) / len(sources) + (50 if node == "town" else 20)
        x = min(x, 258) if node == "town" else x
        (top if above else bottom).append([x, node])
    for row, y in ((top, 40), (bottom, 252)):
        row.sort()
        last = None
        for pair in row:
            x = max(48, pair[0]) if last is None else max(pair[0], last + 92)
            last = x
            pair[0] = x
        over = max(0, (row[-1][0] if row else 0) - 352)
        for x, node in row:
            at[node] = (x - over, y)
    return {node: (round(x, 1), round(y, 1)) for node, (x, y) in at.items()}
