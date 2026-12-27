"""Light, air and the search for the Drying Loft. No DOM, no clock, no luck.

A loft has `rows` x `cols` hooks, numbered row by row. The window is on the left: each row lets in `window[r]` light, and every bundle hung between
a hook and the window takes its own `shade` off it. The vent is in the floor: each column draws `vent[c]` air, and every bundle hung below a hook
takes its own `bulk` off it. `beam` hooks cannot be used. `at` is a list with one hook (or None) per herb."""


def taken(at):
    return {spot: i for i, spot in enumerate(at) if spot is not None}


def light(level, at, spot):
    r, c = divmod(spot, level["cols"])
    used = taken(at)
    shade = sum(level["herbs"][used[s]]["shade"] for s in range(r * level["cols"], spot) if s in used)
    return max(0, level["window"][r] - shade)


def air(level, at, spot):
    r, c = divmod(spot, level["cols"])
    used = taken(at)
    bulk = sum(level["herbs"][used[s]]["bulk"] for s in range(spot + level["cols"], level["rows"] * level["cols"], level["cols"]) if s in used)
    return max(0, level["vent"][c] - bulk)


def neighbours(level, spot):
    r, c = divmod(spot, level["cols"])
    out = []
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if 0 <= r + dr < level["rows"] and 0 <= c + dc < level["cols"]:
            out.append((r + dr) * level["cols"] + c + dc)
    return out


def troubles(level, at, i):
    """What herb `i` is unhappy about where it hangs: a list of short phrases (empty when content)."""
    herb, spot = level["herbs"][i], at[i]
    if spot is None:
        return []
    lo, hi = herb["light"]
    out = []
    got = light(level, at, spot)
    if got < lo:
        out.append("wants more light")
    if got > hi:
        out.append("wants more shade")
    if air(level, at, spot) < herb["air"]:
        out.append("wants more air")
    if herb.get("strong"):
        used = taken(at)
        if any(s in used and level["herbs"][used[s]].get("strong") for s in neighbours(level, spot)):
            out.append("smells too strong beside another strong herb")
    return out


def content(level, at):
    return None not in at and not any(troubles(level, at, i) for i in range(len(at)))


def solutions(level, cap=2):
    """Every way (up to `cap`) to hang all herbs content. Hooks are decided column by column from the window, each column from the floor up, so a
    hook's light and air are final the moment it is decided."""
    rows, cols, herbs = level["rows"], level["cols"], level["herbs"]
    beam = set(level.get("beam", []))
    order = [r * cols + c for c in range(cols) for r in range(rows - 1, -1, -1) if r * cols + c not in beam]
    shade_row = [0] * rows
    bulk_col = [0] * cols
    at = [None] * len(herbs)
    used = {}
    out = []

    def could(i, k):
        lo = herbs[i]["light"][0]
        need = herbs[i]["air"]
        for spot in order[k:]:
            r, c = divmod(spot, cols)
            if max(0, level["window"][r] - shade_row[r]) >= lo and max(0, level["vent"][c] - bulk_col[c]) >= need:
                return True
        return False

    def step(k, left):
        if len(out) >= cap:
            return
        if not left:
            out.append(list(at))
            return
        if len(order) - k < len(left) or not all(could(i, k) for i in left):
            return
        spot = order[k]
        r, c = divmod(spot, cols)
        now_light = max(0, level["window"][r] - shade_row[r])
        now_air = max(0, level["vent"][c] - bulk_col[c])
        for i in list(left):
            herb = herbs[i]
            if not herb["light"][0] <= now_light <= herb["light"][1] or now_air < herb["air"]:
                continue
            if herb.get("strong") and any(s in used and herbs[used[s]].get("strong") for s in neighbours(level, spot)):
                continue
            at[i], used[spot] = spot, i
            shade_row[r] += herb["shade"]
            bulk_col[c] += herb["bulk"]
            left.remove(i)
            step(k + 1, left)
            left.add(i)
            shade_row[r] -= herb["shade"]
            bulk_col[c] -= herb["bulk"]
            at[i] = None
            del used[spot]
        step(k + 1, left)

    step(0, set(range(len(herbs))))
    return out
