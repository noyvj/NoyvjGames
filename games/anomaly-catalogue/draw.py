"""Anomaly Catalogue -- small SVG helpers for the shape drawings. Every shape is drawn in its own box, from (0, 0) to (w, h).
The outline colour and width come from the group the room is drawn in (scene.py); only fills are set here."""

INK = "#d5e6ea"
DARK = "#0c1216"
GLOW = "#ffd877"
TONES = {"a": "#3f6470", "b": "#6e5a47", "c": "#4f6e4b", "d": "#6c4d60", "e": "#7a6938", "f": "#4b5578"}


def num(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def rect(x, y, w, h, fill="none", rx=0, extra=""):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s/>' % (num(x), num(y), num(w), num(h), num(rx), fill, extra)


def circle(x, y, r, fill="none", extra=""):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (num(x), num(y), num(r), fill, extra)


def ellipse(x, y, rx, ry, fill="none", extra=""):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s/>' % (num(x), num(y), num(rx), num(ry), fill, extra)


def line(x1, y1, x2, y2, extra=""):
    return '<line x1="%s" y1="%s" x2="%s" y2="%s"%s/>' % (num(x1), num(y1), num(x2), num(y2), extra)


def poly(points, fill="none", extra=""):
    text = " ".join("%s,%s" % (num(x), num(y)) for x, y in points)
    return '<polygon points="%s" fill="%s"%s/>' % (text, fill, extra)


def path(d, fill="none", extra=""):
    return '<path d="%s" fill="%s"%s/>' % (d, fill, extra)


def text(x, y, words, size=11):
    return '<text x="%s" y="%s" font-size="%s" text-anchor="middle" fill="%s" stroke="none" font-family="sans-serif">%s</text>' % (
        num(x), num(y), num(size), INK, words)


def rays(cx, cy, r, count=7, spread=180, start=0, length=7):
    """Short lines of light round a lit lamp, so light is a shape as well as a colour."""
    import math
    out = []
    for i in range(count):
        a = math.radians(start + spread * i / max(1, count - 1))
        c, s = math.cos(a), math.sin(a)
        out.append(line(cx + c * r, cy + s * r, cx + c * (r + length), cy + s * (r + length)))
    return "".join(out)
