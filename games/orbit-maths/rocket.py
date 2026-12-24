"""Orbit Maths -- the Pad View: a five-part rocket on a dark pad. Each sheet ticked lights one panel of its stage's part; a lit panel also carries a
small mark, and the counts are written beside each part, so nothing is told by colour alone."""

NAMES = ("Pad", "Liftoff", "Burn", "Orbit", "Transfer")
# part outlines bottom to top, (y_top, y_bottom, top half-width, bottom half-width)
PARTS = ((238, 278, 46, 66), (178, 236, 30, 30), (128, 176, 28, 30), (84, 126, 24, 28), (24, 82, 4, 24))
CX = 90
COUNT = 8


def _panels(y0, y1, w0, w1, lit):
    """Eight panels (two across, four down) inside a tapered part."""
    out = []
    height = (y1 - y0) / 4.0
    for i in range(COUNT):
        row, col = 3 - i // 2, i % 2          # fill from the bottom up
        ya, yb = y0 + row * height + 1, y0 + (row + 1) * height - 1
        half = lambda y: w0 + (w1 - w0) * (y - y0) / (y1 - y0)
        sides = (-1, 0) if col == 0 else (0, 1)
        xa = [CX + sides[0] * half(ya) + 1, CX + sides[1] * half(ya) - 1]
        xb = [CX + sides[1] * half(yb) - 1, CX + sides[0] * half(yb) + 1]
        on = i < lit
        out.append('<polygon class="seg%s" points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f"/>' % (
            " lit" if on else "", xa[0], ya, xa[1], ya, xb[0], yb, xb[1], yb))
        if on and yb - ya > 6:
            mx, my = (xa[0] + xa[1] + xb[0] + xb[1]) / 4.0, (ya + yb) / 2.0
            out.append('<circle class="seg-mark" cx="%.1f" cy="%.1f" r="2"/>' % (mx, my))
    return "".join(out)


def label(counts):
    return "Rocket Heron on the pad. " + ", ".join("%s: %d of %d lit" % (n, c, COUNT) for n, c in zip(NAMES, counts)) + "."


def pad_svg(counts, launched=False):
    """`counts`: ticked sheets per stage (0 to 8). `launched` adds the flight frame: the rocket lifted with a flame under it."""
    parts = []
    for i, (spec, lit) in enumerate(zip(PARTS, counts)):
        parts.append('<g class="part%s">%s</g>' % (" done" if lit >= COUNT else "", _panels(*spec, lit=min(COUNT, max(0, lit)))))
    body, mount = "".join(parts[1:]), parts[0]
    flame = '<g class="om-flame"><polygon class="f-flame" points="66,236 114,236 90,296"/><polygon class="f-lit" points="78,236 102,236 90,268"/></g>' if launched else ""
    lift = '<g class="om-rocket%s">%s%s</g>' % (" flown" if launched else "", flame, body)
    words = []
    for (y0, y1, _a, _b), name, lit in zip(PARTS, NAMES, counts):
        y = (y0 + y1) // 2
        words.append('<text class="pad-name" x="176" y="%d">%s</text><text class="pad-count" x="176" y="%d">%d of %d%s</text>' % (
            y, name, y + 14, lit, COUNT, " ✓" if lit >= COUNT else ""))
    stars = "".join('<circle class="f-star" cx="%d" cy="%d" r="1"/>' % p for p in ((16, 30), (36, 92), (150, 44), (262, 20), (246, 120), (20, 180), (274, 200)))
    ground = '<polygon class="f-c" points="0,282 90,276 180,284 290,278 290,300 0,300"/>'
    return ('<svg viewBox="0 -44 290 344" class="om-pad-svg" role="img" aria-label="%s">%s%s%s%s%s</svg>'
            % (label(counts) + (" It has launched." if launched else ""), stars, mount, lift, ground, "".join(words)))
