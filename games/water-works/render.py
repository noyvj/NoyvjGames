"""Water Works -- the SVG pictures: the valley map and the wall map of the Atlas. Pure text from game data (never from typed text).

Water is never told by colour alone: a bought channel is a solid line with its share and units written on it, one not yet bought is a thin dashed line with
its price, and the thickness of every stretch follows the water in it."""

import layout
import model


def n(value):
    return "%g" % round(value, 1)


def width(amount, supply):
    return 1.5 + 9 * min(1.0, amount / max(1, supply))


def curve(a, b, bend, t=0.5):
    """A quadratic from a to b, bowed sideways by `bend`, with the point at its middle (or `t` of the way along, for a label)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = (dx * dx + dy * dy) ** 0.5 or 1
    cx, cy = mx - dy / length * bend, my + dx / length * bend
    path = "M%s,%s Q%s,%s %s,%s" % (n(a[0]), n(a[1]), n(cx), n(cy), n(b[0]), n(b[1]))
    s = 1 - t
    middle = (s * s * a[0] + 2 * s * t * cx + t * t * b[0], s * s * a[1] + 2 * s * t * cy + t * t * b[1])
    return path, middle


def text(x, y, words, cls="ww-label", anchor="middle"):
    return '<text class="%s" x="%s" y="%s" text-anchor="%s">%s</text>' % (cls, n(x), n(y), anchor, words.replace("&", "&amp;"))


def poly(points, cls, x=0, y=0):
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%s,%s" % (n(x + px), n(y + py)) for px, py in points))


def hills(seed):
    """Low-poly hills, a different skyline for each valley but always the same one for the same valley."""
    out = []
    for i in range(7):
        k = (seed * 37 + i * 53) % 97
        x = i * 66 - 30 + k % 29
        top = (8 if i % 2 else 196) + k % 40
        out.append(poly([(0, 62), (24 + k % 17, 0), (40 + k % 23, 22), (52 + k % 19, 8), (92, 62)], "ww-hill", x, top))
        out.append(poly([(24 + k % 17, 0), (40 + k % 23, 22), (46, 62), (28, 62)], "ww-hill-lit", x, top))
    return "".join(out)


def _house(x, y):
    return poly([(-6, 0), (-6, -7), (0, -13), (6, -7), (6, 0)], "ww-house", x, y)


def node_art(valley, node, x, y):
    if node == "spring":
        return poly([(-16, 10), (-4, -14), (4, -2), (8, -9), (18, 10)], "ww-rock", x, y) + poly([(-4, -14), (4, -2), (0, 10), (-6, 4)], "ww-rock-lit", x, y)
    if node in ("f1", "f2"):
        return poly([(0, -7), (7, 0), (0, 7), (-7, 0)], "ww-fork", x, y)
    if node == "j":
        return poly([(-13, 0), (-7, -7), (8, -6), (13, 1), (6, 7), (-8, 6)], "ww-pool", x, y)
    if node == "marsh":
        art = poly([(-24, 0), (-14, -10), (12, -11), (24, 1), (11, 11), (-15, 9)], "ww-marsh", x, y)
        for rx in (-13, -5, 4, 13):
            art += '<line class="ww-reed" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (n(x + rx), n(y + 6), n(x + rx + 2), n(y - 12))
        return art
    if node == "town":
        return _house(x - 14, y + 8) + _house(x, y + 2) + _house(x + 14, y + 8)
    if node == "end":
        if "down" in valley["needs"]:
            return _house(x - 7, y + 4) + _house(x + 8, y + 9)
        return poly([(-6, -9), (10, 0), (-6, 9)], "ww-fork", x, y)
    art = poly([(-22, 8), (-12, -9), (22, -9), (12, 8)], "ww-field", x, y)
    for fx in (-9, 0, 9):
        art += '<line class="ww-furrow" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (n(x + fx - 5), n(y + 8), n(x + fx + 5), n(y - 9))
    return art


def _part(x, y, words, bought, ghost, item, price):
    cls = "ww-part" + (" bought" if bought else "") + (" ww-ghost" if ghost else "")
    label = words if bought else "%s, cost %d" % (words, price)
    w = 6.3 * len(label) + 12
    x = min(max(x, w / 2 + 3), layout.W - w / 2 - 3)
    return ('<g class="ww-item" data-item="%s"><rect class="%s" x="%s" y="%s" width="%s" height="17" rx="5"/>%s</g>'
            % (item, cls, n(x - w / 2), n(y), n(w), text(x, y + 12.5, label, "ww-small")))


def node_words(valley, plan, node, arrived, year):
    name = layout.name_of(valley, node)
    if node == "town":
        piped = arrived.get("town", 0) if "filter" in plan["buy"] else 0
        return "Town: %d clean" % (piped + model.wells(valley, plan["buy"], "town"))
    if node.startswith("farm"):
        return "%s: %d" % (name, arrived.get(node, 0))
    if node == "marsh":
        return "Marsh: %d" % max(0, arrived.get("marsh", 0) - model.drawdown(valley, plan["buy"]))
    if node == "end" and "down" in valley["needs"]:
        return "Village: %d" % arrived.get("end", 0)
    if node == "spring":
        return "Spring: %d" % valley["supply" if year == "normal" else "dry"]
    return name


def node_label(valley, node, x, y, words):
    """Each kind of place has its own side for its name, so names stay off the channels."""
    if node in ("f1", "f2", "j"):
        return text(x - 10, y - 11 if node != "j" else y + 1, words, "ww-label", "end")
    if node == "spring":
        return text(x - 24, y + 28, words, "ww-label", "start")
    if node == "end":
        return text(x + 28, y - 19, words, "ww-label", "end")
    if node == "marsh":
        return text(x, y - 18, words)
    if node == "town":
        return text(x, y - 18, words)
    return text(x, y + 26 if y > 200 else y - 17, words)


def part_art(valley, plan, at, ghost_items):
    out = []
    farm = next((c[2] for c in valley["channels"] if c[2].startswith("farm")), "f1")
    for part in valley["parts"]:
        pid, kind, price = part[0], part[1], part[-1]
        bought, ghost = pid in plan["buy"], pid in ghost_items
        if kind == "filter":
            x, y = at["town"]
            out.append(_part(x + 72, y - 10, "Filter", bought, ghost, pid, price))
        elif kind == "well" and part[2] == "town":
            x, y = at["town"]
            out.append(_part(x + 72, y + 10, "Well +%d" % part[3], bought, ghost, pid, price))
        elif kind == "well":
            x, y = at[farm]
            out.append(_part(x - 70, y - 8, "Well +%d" % part[3], bought, ghost, pid, price))
        else:
            x, y = at[part[2]]
            out.append(_part(x - 36, y + 36, "Store", bought, ghost, pid, price))
    return "".join(out)


def height(valley, at):
    """The picture stops under the river when nothing sits below it."""
    if any(y > 200 for _x, y in at.values()):
        return layout.H
    return 232 if any(p[1] == "reservoir" for p in valley["parts"]) else 212


def _river(valley, at, taken, supply):
    out = []
    line = layout.river(valley)
    for a, b in zip(line, line[1:]):
        amount = taken.get("river:" + a, 0)
        path, middle = curve(at[a], at[b], 6)
        out.append('<path class="ww-river-bed" d="%s"/>' % path)
        if amount:
            out.append('<path class="ww-water" stroke-width="%s" d="%s"/>' % (n(width(amount, supply)), path))
        out.append(text(middle[0], middle[1] + 20, "river %d" % amount, "ww-small ww-flow"))
    for node in valley["order"]:
        if node in line:
            continue
        amount = taken.get("river:" + node, 0)
        path, middle = curve(at[node], at[valley["next"][node]], -14)
        out.append('<path class="ww-return" d="%s"/>' % path)
        if amount:
            out.append('<path class="ww-water" stroke-width="%s" d="%s"/>' % (n(width(amount, supply)), path))
            out.append(text(middle[0] + 18, middle[1], "back %d" % amount, "ww-small ww-flow"))
    return out


def _channel(valley, at, plan, taken, ghost_items, supply):
    out, pairs = [], {}
    for cid, start, to, _cap, price in valley["channels"]:
        twin = pairs.get((start, to), 0)
        pairs[(start, to)] = twin + 1
        many = sum(1 for c in valley["channels"] if (c[1], c[2]) == (start, to)) > 1
        bend = (52 if twin else -40) if many else (10 if at[to][1] < at[start][1] else -10)
        path, middle = curve(at[start], at[to], bend, 0.72 if start == "j" else 0.5)
        bought, ghost = cid in plan["buy"], cid in ghost_items
        group = '<g class="ww-item" data-item="%s"><path class="ww-hit" d="%s"/>' % (cid, path)
        if ghost:
            group += '<path class="ww-ghost-line" d="%s"/>' % path
        if bought:
            amount = taken.get(cid, 0)
            group += '<path class="ww-canal" d="%s"/>' % path
            if amount:
                group += '<path class="ww-water" stroke-width="%s" d="%s"/>' % (n(width(amount, supply)), path)
            words = "%d%% = %d" % (plan["dials"].get(cid, 0), amount)
        else:
            group += '<path class="ww-unbuilt" d="%s"/>' % path
            words = "cost %d" % price
        group += text(middle[0], middle[1] + 4, words, "ww-small ww-tag" + (" bought" if bought else ""))
        out.append(group + "</g>")
    return out


def map_svg(valley, plan, taken, arrived, year, ghost_items, index, label):
    """The valley with this plan in this year. `ghost_items` are the ids the suggestion ladder points at."""
    at = layout.places(valley)
    supply = valley["supply"]
    tall = height(valley, at)
    out = ['<svg class="ww-map" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (layout.W, tall, label.replace('"', "'")),
           '<rect class="ww-ground" x="0" y="0" width="%d" height="%d" rx="12"/>' % (layout.W, tall), hills(index)]
    out += _river(valley, at, taken, supply)
    out += _channel(valley, at, plan, taken, ghost_items, supply)
    for node, (x, y) in at.items():
        out.append(node_art(valley, node, x, y))
    for node, (x, y) in at.items():
        out.append(node_label(valley, node, x, y, node_words(valley, plan, node, arrived, year)))
    out.append(part_art(valley, plan, at, ghost_items))
    out.append("</svg>")
    return "".join(out)


def atlas_svg(chapters, stamps, open_chapters, label):
    """The wall map: one six-sided plot per valley, chapters as rows along the river. The stamp is a shape: circle, half circle, star."""
    out = ['<svg class="ww-atlas" viewBox="0 0 340 180" role="img" aria-label="%s">' % label,
           '<path class="ww-atlas-river" d="M0,18 C90,30 20,52 120,54 S330,80 240,92 S40,112 150,126 S320,150 340,164"/>']
    for row, chapter in enumerate(chapters):
        y = 20 + row * 34
        for i, valley in enumerate(chapter["valleys"]):
            x = 24 + i * 40 + (row % 2) * 14
            stamp = stamps.get(valley["id"], 0)
            cls = "ww-hex s%d" % stamp + ("" if row in open_chapters else " shut")
            out.append(poly([(0, -16), (15, -8), (15, 8), (0, 16), (-15, 8), (-15, -8)], cls, x, y))
            out.append(text(x, y + 5, (valley["id"][1:].lstrip("0"), "○", "◐", "★")[stamp], "ww-mark s%d" % stamp))
    out.append("</svg>")
    return "".join(out)
