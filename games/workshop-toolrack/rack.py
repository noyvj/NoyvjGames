"""Tool Tidy: tool shapes, the rack's rules and a search for ways to hang everything. No DOM.

A level: {"rows", "cols", "blocked": [[r, c]], "tools": [[name, use, shape, flags]], "rules": [[rule, ...]], "wish": [rule, ...]}.
Uses are "cut", "strike", "measure" and "join"; flags may hold "H" (heavy) and "D" (used daily). A placement is {tool index: squares}."""

SHAPES = {"one": [(0, 0)], "two": [(0, 0), (0, 1)], "three": [(0, 0), (0, 1), (0, 2)], "ell": [(0, 0), (1, 0), (1, 1)],
          "block": [(0, 0), (0, 1), (1, 0), (1, 1)]}
USES = {"cut": "cutting", "strike": "striking", "measure": "measuring", "join": "joining"}


def normal(cells):
    cells = sorted(cells)
    r0, c0 = cells[0]
    return tuple((r - r0, c - c0) for r, c in cells)


def turn(shape, turns):
    """A tool turned a quarter clockwise `turns` times, squares relative to its first in reading order."""
    cells = list(SHAPES[shape])
    for _ in range(turns % 4):
        cells = [(c, -r) for r, c in cells]
    return normal(cells)


def rule_words(level, rule):
    kind = rule[0]
    if kind == "together":
        return "Tools of one use hang together, side by side."
    if kind == "low":
        return "Heavy tools touch the bottom row."
    if kind == "reach":
        return "Daily tools touch row %d, at hand height." % (level["rows"] // 2 + 1)
    if kind == "apart":
        return "%s tools never touch %s tools." % (USES[rule[1]].capitalize(), USES[rule[2]])
    if kind == "sides":
        return "%s tools touch a side wall." % USES[rule[1]].capitalize()
    if kind == "top":
        return "Nothing hangs on the top row."
    return "Column %d stays clear for the ladder." % (rule[1] + 1)


def touching(a, b):
    spots = set(b)
    return any((r + dr, c + dc) in spots for r, c in a for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def connected(groups):
    """True when the given tools (lists of squares) form one touching group."""
    if len(groups) < 2:
        return True
    left = list(groups[1:])
    joined = [groups[0]]
    while left:
        near = next((g for g in left if any(touching(g, j) for j in joined)), None)
        if near is None:
            return False
        left.remove(near)
        joined.append(near)
    return True


def fits_rule(level, rule, index, cells):
    """The part of a rule one tool can break on its own."""
    _, use, _, flags = level["tools"][index]
    kind = rule[0]
    if kind == "low":
        return "H" not in flags or any(r == level["rows"] - 1 for r, _ in cells)
    if kind == "reach":
        return "D" not in flags or any(r == level["rows"] // 2 for r, _ in cells)
    if kind == "sides":
        return use != rule[1] or any(c in (0, level["cols"] - 1) for _, c in cells)
    if kind == "top":
        return all(r for r, _ in cells)
    if kind == "column":
        return all(c != rule[1] for _, c in cells)
    return True


def rule_met(level, rule, placed):
    """Whether the hanging tools keep a rule (a group is judged only among the tools already hung)."""
    kind = rule[0]
    tools = level["tools"]
    if kind == "together":
        return all(connected([cells for i, cells in placed.items() if tools[i][1] == use]) for use in USES)
    if kind == "apart":
        first = [c for i, c in placed.items() if tools[i][1] == rule[1]]
        second = [c for i, c in placed.items() if tools[i][1] == rule[2]]
        return not any(touching(a, b) for a in first for b in second)
    return all(fits_rule(level, rule, i, cells) for i, cells in placed.items())


def spots(level, index):
    """Every way to hang one tool: tuples of squares."""
    blocked = {tuple(b) for b in level["blocked"]}
    out = []
    for turns in range(4):
        shape = turn(level["tools"][index][2], turns)
        for r in range(level["rows"]):
            for c in range(level["cols"]):
                cells = tuple((r + dr, c + dc) for dr, dc in shape)
                if all(0 <= y < level["rows"] and 0 <= x < level["cols"] and (y, x) not in blocked for y, x in cells) and cells not in out:
                    out.append(cells)
    return out


def solve(level, placed=None, extra=(), limit=1):
    """Up to `limit` ways to hang every tool keeping every rule (and `extra` rules), keeping `placed` where it is."""
    rules = list(level["rules"]) + list(extra)
    placed = {k: tuple(v) for k, v in (placed or {}).items()}
    if not all(rule_met(level, rule, placed) for rule in rules if rule[0] != "together"):
        return []
    tools = level["tools"]
    options = {i: [s for s in spots(level, i) if all(fits_rule(level, rule, i, s) for rule in rules)]
               for i in range(len(tools)) if i not in placed}
    order = sorted(options, key=lambda i: (len(options[i]), tools[i][1], i))
    apart = [(r[1], r[2]) for r in rules if r[0] == "apart"]
    together = any(r[0] == "together" for r in rules)
    group = {use: [i for i, t in enumerate(tools) if t[1] == use] for use in USES}
    out = []

    def hang(k, taken):
        if k == len(order):
            if all(rule_met(level, rule, placed) for rule in rules):
                out.append(dict(placed))
            return len(out) >= limit
        i = order[k]
        use = tools[i][1]
        for cells in options[i]:
            if any(s in taken for s in cells):
                continue
            if any(touching(cells, other) for a, b in apart for j, other in placed.items()
                   if (use == a and tools[j][1] == b) or (use == b and tools[j][1] == a)):
                continue
            placed[i] = cells
            done = together and all(j in placed for j in group[use]) and not connected([placed[j] for j in group[use]])
            if not done and hang(k + 1, taken | set(cells)):
                del placed[i]
                return True
            del placed[i]
        return False

    hang(0, {s for cells in placed.values() for s in cells})
    return out
