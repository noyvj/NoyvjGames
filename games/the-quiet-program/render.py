"""The Quiet Program -- the drawings, as SVG text and positions: tonight's net, the Harrow Net map and the keepsakes.

The page lays real HTML (station names, envelopes) over the net drawing, placed by the shares returned here, so words stay readable on a phone.
Lines are told apart by shape: working lines are solid, flickering ones dashed, broken ones are two stubs with a gap. No colour alone."""

import net

UX, UY = 100, 84
PAD_X, PAD_Y, PAD_FOOT = 62, 52, 70


def frame(nodes):
    """(left, top, width, height) of the drawing that holds these stations."""
    xs = [net.NODES[n][1] for n in nodes]
    ys = [net.NODES[n][2] for n in nodes]
    spare = max(0, 3 - (max(xs) - min(xs))) * UX / 2
    left = min(xs) * UX - PAD_X - spare
    top = min(ys) * UY - PAD_Y
    return left, top, (max(xs) - min(xs)) * UX + 2 * (PAD_X + spare), max(1, max(ys) - min(ys)) * UY + PAD_Y + PAD_FOOT


def point(node):
    return net.NODES[node][1] * UX, net.NODES[node][2] * UY


def shares(node, box, dy=0):
    """Where a station sits (or a point `dy` units below it), as percentages of the drawing."""
    x, y = point(node)
    y += dy
    return {"x": round(100 * (x - box[0]) / box[2], 2), "y": round(100 * (y - box[1]) / box[3], 2)}


def _line(a, b, cls):
    return '<line class="%s" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % ((cls,) + a + b)


def _station(node, cls):
    x, y = point(node)
    ring = '<circle class="ring" cx="%d" cy="%d" r="21"/>' % (x, y) if "lit" in cls or "home" in cls else ""
    return ('<g class="station %s">%s<polygon class="face" points="%d,%d %d,%d %d,%d %d,%d %d,%d %d,%d"/>'
            '<polygon class="side" points="%d,%d %d,%d %d,%d %d,%d"/></g>') % (
        cls, ring, x - 15, y, x - 8, y - 13, x + 8, y - 13, x + 15, y, x + 8, y + 13, x - 8, y + 13,
        x, y, x + 15, y, x + 8, y + 13, x - 8, y + 13)


def _link(a, b, kind, extra=""):
    p, q = point(a), point(b)
    if kind == "down":
        near = (p[0] + (q[0] - p[0]) * 0.38, p[1] + (q[1] - p[1]) * 0.38)
        far = (p[0] + (q[0] - p[0]) * 0.62, p[1] + (q[1] - p[1]) * 0.62)
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        cross = '<path class="break" d="M%.1f %.1f l10 10 m0 -10 l-10 10"/>' % (mx - 5, my - 5)
        return _line(p, near, "link down" + extra) + _line(far, q, "link down" + extra) + cross
    return _line(p, q, "link %s%s" % (kind, extra))


def net_svg(ev, beat, label):
    """Tonight's net. `beat`: the next beat, which decides whether flickering lines are lit."""
    box = frame(ev.nodes)
    out = ['<svg class="net-svg" viewBox="%.0f %.0f %.0f %.0f" role="img" aria-label="%s">' % (box[0], box[1], box[2], box[3], label)]
    for link in ev.order:
        a, b = link.split("-")
        kind = ev.links[link]
        extra = " dark" if kind == "flaky" and beat % 2 == 0 else ""
        out.append(_link(a, b, kind, extra))
        if ev.ignored == link:
            p, q = point(a), point(b)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            out.append('<g class="unseen"><circle cx="%.1f" cy="%.1f" r="12"/><text x="%.1f" y="%.1f">?</text></g>' % (mx, my, mx, my + 5))
    out.extend(_station(n, "") for n in ev.nodes)
    out.append("</svg>")
    return "".join(out)


def map_svg(lit, label):
    """The whole Harrow Net: every wired pair, with the delivered stations lit (filled and ringed)."""
    box = frame(net.ORDER)
    out = ['<svg class="net-svg map-svg" viewBox="%.0f %.0f %.0f %.0f" role="img" aria-label="%s">' % (box[0], box[1], box[2], box[3], label)]
    for a, b in net.WIRING:
        out.append(_link(a, b, "open", " lit" if a in lit and b in lit else " faint"))
    out.extend(_station(n, "lit" if n in lit else "") for n in net.ORDER)
    for n in net.ORDER:
        x, y = point(n)
        out.append('<text class="map-name" x="%d" y="%d">%s</text>' % (x, y + 34, net.name(n)))
    out.append("</svg>")
    return "".join(out)


KEEPSAKES = {
    "cup": '<polygon points="5,9 23,9 20,24 8,24"/><path class="stroke" d="M22 12c6 0 6 8-2 8"/><path class="stroke" d="M10 6l1-3m5 3l1-3"/>',
    "key": '<circle cx="10" cy="10" r="6"/><path class="stroke" d="M14 14l10 10m-4 0l3-3"/>',
    "leaf": '<polygon points="5,23 8,11 16,5 25,5 23,15 17,22"/><path class="stroke" d="M4 25L19 10"/>',
    "kite": '<polygon points="14,2 24,11 14,21 5,11"/><path class="stroke" d="M14 21l-3 6"/>',
    "note": '<ellipse cx="9" cy="22" rx="5" ry="4"/><ellipse cx="21" cy="19" rx="5" ry="4"/><path class="stroke" d="M13 22V6l12-3v16"/>',
    "shell": '<polygon points="14,4 25,13 21,24 7,24 3,13"/><path class="stroke" d="M14 24V6M14 24L6 13m8 11l8-11"/>',
    "clock": '<circle cx="14" cy="14" r="11"/><path class="stroke inner" d="M14 7v7l5 3"/>',
    "bell": '<polygon points="14,4 20,8 22,19 25,22 3,22 6,19 8,8"/><circle cx="14" cy="25" r="3"/>',
    "lamp": '<polygon points="8,4 20,4 23,14 5,14"/><path class="stroke" d="M14 14v9m-6 1h12"/>',
}


def keepsake(kind):
    return '<svg class="keepsake" viewBox="0 0 28 28" aria-hidden="true">%s</svg>' % KEEPSAKES[kind]
