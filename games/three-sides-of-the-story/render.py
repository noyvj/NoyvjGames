"""The drawings, as SVG strings: the low-poly town with its shrinking reservoir, the gauge and each person's mark. Colours come from CSS classes."""

_MARKS = {
    "leaf": '<path d="M5 19C4 10 10 5 20 4c0 9-5 15-14 14"/><path d="M5 20c3-6 7-9 11-11" class="mark-line"/>',
    "pipe": '<path d="M3 8h9a5 5 0 0 1 5 5v8h-5v-7H3z"/><path d="M1 6h3v10H1z"/>',
    "cross": '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>',
    "table": '<path d="M2 9h20v3H2z"/><path d="M5 12h2v8H5zM17 12h2v8h-2z"/><circle cx="12" cy="5" r="3"/>',
}


def mark(name):
    return '<svg class="mark" viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg>' % _MARKS[name]


def _poly(cls, points):
    return '<polygon class="%s" points="%s"/>' % (cls, points)


def _place(thread, here, x, y, label, shapes):
    on = " here" if thread == here else ""
    ring = '<ellipse class="ring" cx="%d" cy="%d" rx="34" ry="9"/>' % (x, y + 2) if on else ""
    return '<g class="place%s" data-place="%s">%s%s<text x="%d" y="%d">%s</text></g>' % (on, thread, ring, shapes, x, y + 16, label)


def town(reservoir, here):
    """Hills, the reservoir (its water shrinks with the level) and the four places. The thread being played is ringed and named."""
    fill = max(0.0, min(1.0, reservoir / 60.0))
    rx, ry = int(40 + 70 * fill), int(9 + 20 * fill)
    out = ['<svg class="town" viewBox="0 0 360 150" role="img" aria-label="Calder Weir. The reservoir holds %d percent." '
           'preserveAspectRatio="xMidYMid meet">' % reservoir]
    out.append(_poly("hill-a", "0,80 60,22 130,70 170,40 250,78 310,30 360,66 360,150 0,150"))
    out.append(_poly("hill-b", "0,104 70,62 140,100 210,68 290,108 360,88 360,150 0,150"))
    out.append(_poly("bed", "70,124 108,92 214,90 262,122 216,146 110,146"))
    cx, cy = 165, 120
    pts = [(cx - rx, cy), (cx - rx * 0.6, cy - ry * 0.85), (cx + rx * 0.5, cy - ry), (cx + rx, cy - ry * 0.1), (cx + rx * 0.55, cy + ry * 0.8),
           (cx - rx * 0.55, cy + ry * 0.85)]
    out.append(_poly("water", " ".join("%d,%d" % p for p in pts)))
    out.append(_poly("glint", "%d,%d %d,%d %d,%d" % (cx - rx // 2, cy - 2, cx - rx // 6, cy - ry // 2, cx + rx // 4, cy - 1)))
    out.append(_place("ilse", here, 54, 62, "Terraces",
                      _poly("terrace", "24,60 84,60 78,54 30,54") + _poly("terrace", "34,50 74,50 68,44 40,44")
                      + "".join(_poly("tree", "%d,44 %d,30 %d,44" % (x, x + 6, x + 12)) for x in (36, 50, 64))))
    out.append(_place("dev", here, 298, 96, "Plant",
                      _poly("wall", "276,96 276,74 302,74 302,96") + _poly("wall", "302,96 302,82 322,82 322,96")
                      + _poly("roof", "274,74 289,62 304,74")))
    out.append(_place("rosa", here, 44, 116, "Clinic",
                      _poly("wall", "24,116 24,94 64,94 64,116") + _poly("roof", "20,94 44,80 68,94")
                      + _poly("cross-mark", "41,98 47,98 47,103 52,103 52,109 47,109 47,114 41,114 41,109 36,109 36,103 41,103")))
    out.append(_place("council", here, 196, 62, "Hall",
                      _poly("wall", "174,62 174,44 218,44 218,62") + _poly("roof", "170,44 196,30 222,44")
                      + "".join(_poly("door", "%d,62 %d,48 %d,48 %d,62" % (x, x, x + 5, x + 5)) for x in (180, 193, 206))))
    out.append("</svg>")
    return "".join(out)


def gauge(reservoir):
    """A round-shouldered jar with the water level in it."""
    height = max(2, min(100, reservoir)) * 0.6
    top = 66 - height
    return ('<svg class="jar" viewBox="0 0 40 72" aria-hidden="true" focusable="false"><path class="jar-body" d="M6 4h28v58a6 6 0 0 1-6 6H12a6 6 0 0 1-6-6z"/>'
            '<g class="jar-water"><path d="M8 %.1fq6 -3 12 0t12 0V62a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4z"/></g>'
            '<path class="jar-mark" d="M6 48h6M6 36h6M6 24h6"/></svg>') % top
