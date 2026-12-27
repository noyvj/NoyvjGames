"""Air Ways' duct sections and solver. Pure Python, no DOM, no clock, no luck.

A duct's ends are a set of sides (N 1, E 2, S 4, W 8); turning it moves them a quarter turn clockwise. A plan is sound when every end meets an end
next to it and air from a fan reaches every duct. `solutions` tries every way of turning every section, so a level with one result is proved."""

N, E, S, W = 1, 2, 4, 8
SIDES = ((N, -1, 0, S), (E, 0, 1, W), (S, 1, 0, N), (W, 0, -1, E))


def turn(mask, times=1):
    for _ in range(times % 4):
        mask = ((mask << 1) | (mask >> 3)) & 15
    return mask


def least_turns(mask, wanted):
    """How many quarter turns clockwise bring `mask` to `wanted`."""
    return next(k for k in range(4) if turn(mask, k) == wanted)


def neighbour(masks, r, c, dr, dc):
    rr, cc = r + dr, c + dc
    return (rr, cc) if 0 <= rr < len(masks) and 0 <= cc < len(masks[0]) else None


def leaks(masks):
    """[((r, c), side)] for every end that meets no end."""
    out = []
    for r, row in enumerate(masks):
        for c, mask in enumerate(row):
            for side, dr, dc, back in SIDES:
                if mask & side:
                    other = neighbour(masks, r, c, dr, dc)
                    if other is None or not masks[other[0]][other[1]] & back:
                        out.append(((r, c), side))
    return out


def reached(masks, fans):
    """The squares air gets to, in the order it gets there."""
    order, seen = [], set(fans)
    queue = list(fans)
    while queue:
        r, c = queue.pop(0)
        order.append((r, c))
        for side, dr, dc, back in SIDES:
            other = neighbour(masks, r, c, dr, dc)
            if other and other not in seen and masks[r][c] & side and masks[other[0]][other[1]] & back:
                seen.add(other)
                queue.append(other)
    return order


def solutions(masks, fans, limit=2):
    """Every sound way of turning the sections (up to `limit`). Rock squares have mask 0."""
    height, width = len(masks), len(masks[0])
    ducts = [(r, c) for r in range(height) for c in range(width) if masks[r][c]]
    found = []

    def shrink(domains):
        changed = True
        while changed:
            changed = False
            for r, c in ducts:
                for side, dr, dc, back in SIDES:
                    other = neighbour(masks, r, c, dr, dc)
                    if other is None or not masks[other[0]][other[1]]:
                        keep = {m for m in domains[(r, c)] if not m & side}
                    else:
                        allowed = {bool(m & back) for m in domains[other]}
                        keep = {m for m in domains[(r, c)] if bool(m & side) in allowed}
                    if keep != domains[(r, c)]:
                        if not keep:
                            return False
                        domains[(r, c)] = keep
                        changed = True
        return True

    def search(domains):
        if len(found) >= limit or not shrink(domains):
            return
        open_ = [cell for cell in ducts if len(domains[cell]) > 1]
        if not open_:
            plan = [[next(iter(domains[(r, c)])) if masks[r][c] else 0 for c in range(width)] for r in range(height)]
            if len(reached(plan, fans)) == len(ducts):
                found.append(plan)
            return
        cell = min(open_, key=lambda x: len(domains[x]))
        for m in sorted(domains[cell]):
            trial = {k: set(v) for k, v in domains.items()}
            trial[cell] = {m}
            search(trial)

    search({(r, c): {turn(masks[r][c], k) for k in range(4)} for r, c in ducts})
    return found
