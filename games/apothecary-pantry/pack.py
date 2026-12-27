"""The larder with no DOM. Squares are numbered row by row from the top left; an item's "spot" is its top left square. Each row has a `reach` (0 is
at hand, higher is more of a stretch). An item's stretch is its uses a day times the easiest row it covers. `cool` rows are the stone shelves.
Tags: "cool" items must stand wholly on cool rows; a "strong" item may not stand beside (up, down, left or right of) a "mild" one."""


def cells(level, i, spot):
    """The squares item `i` covers with its corner at `spot`, or None if it would stick out."""
    item, rows, cols = level["items"][i], level["rows"], level["cols"]
    if not 0 <= spot < rows * cols:
        return None
    r, c = divmod(spot, cols)
    if r + item["h"] > rows or c + item["w"] > cols:
        return None
    return [(r + dr) * cols + c + dc for dr in range(item["h"]) for dc in range(item["w"])]


def beside(level, squares):
    cols, total = level["cols"], level["rows"] * level["cols"]
    out = set()
    for s in squares:
        for other, ok in ((s - cols, s >= cols), (s + cols, s + cols < total), (s - 1, s % cols > 0), (s + 1, s % cols < cols - 1)):
            if ok:
                out.add(other)
    return out - set(squares)


def stretch_of(level, i, spot):
    return level["items"][i]["uses"] * min(level["reach"][s // level["cols"]] for s in cells(level, i, spot))


def stretch(level, at):
    return sum(stretch_of(level, i, spot) for i, spot in enumerate(at) if spot is not None)


def on_cool(level, i, spot):
    return all(s // level["cols"] in level["cool"] for s in cells(level, i, spot))


def breaks(level, at):
    """[item, why] for every shelf rule broken by the items placed so far."""
    out, items = [], level["items"]
    for i, spot in enumerate(at):
        if spot is None:
            continue
        if items[i]["tag"] == "cool" and not on_cool(level, i, spot):
            out.append([i, "%s must stand on a cool shelf" % items[i]["name"]])
        if items[i]["tag"] == "strong":
            around = beside(level, cells(level, i, spot))
            for j, other in enumerate(at):
                if other is not None and items[j]["tag"] == "mild" and around & set(cells(level, j, other)):
                    out.append([i, "%s stands beside %s" % (items[i]["name"], items[j]["name"])])
    return out


def best(level):
    """(least stretch, spot per item) over every way to pack the larder, by searching and cutting off hopeless branches."""
    items = level["items"]
    order = sorted(range(len(items)), key=lambda i: (-items[i]["w"] * items[i]["h"], -items[i]["uses"]))
    options = []
    for i in range(len(items)):
        found = []
        for spot in range(level["rows"] * level["cols"]):
            squares = cells(level, i, spot)
            if squares is None or (items[i]["tag"] == "cool" and not on_cool(level, i, spot)):
                continue
            mask = sum(1 << s for s in squares)
            found.append((stretch_of(level, i, spot), spot, mask, sum(1 << s for s in beside(level, squares))))
        options.append(sorted(found))
    if not all(options):
        return None
    floor = [0] * (len(order) + 1)
    for k in range(len(order) - 1, -1, -1):
        floor[k] = floor[k + 1] + options[order[k]][0][0]
    result = [None, None]
    at = [None] * len(items)

    def place(k, used, near_strong, mild, cost):
        if result[0] is not None and cost + floor[k] >= result[0]:
            return
        if k == len(order):
            result[0], result[1] = cost, list(at)
            return
        i = order[k]
        tag = items[i]["tag"]
        for extra, spot, mask, around in options[i]:
            if mask & used or (tag == "mild" and mask & near_strong) or (tag == "strong" and around & mild):
                continue
            at[i] = spot
            place(k + 1, used | mask, near_strong | (around if tag == "strong" else 0), mild | (mask if tag == "mild" else 0), cost + extra)
            at[i] = None

    place(0, 0, 0, 0, 0)
    return None if result[0] is None else (result[0], result[1])
