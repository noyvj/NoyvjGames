"""Robot Repair Shop -- the faceted robot drawn as SVG, posed by the motions of the last press. Left and right are as you see them on screen.

A pose is a list of (motion, twice). Every part that moved carries the class "moved" (a thick outline and, if animation is on, a small wiggle), a
twice-fired motion adds a small "x2" mark, and the page prints the same motions in words next to the picture, so nothing is told by shape or colour
alone. Each half of a chain robot is drawn as its own figure."""

import rules

W = 160
H = 176


def _pts(points):
    return " ".join("%g,%g" % p for p in points)


def _poly(cls, points, extra=""):
    return '<polygon class="%s" points="%s"%s/>' % (cls, _pts(points), extra)


def _part(name, side, pose):
    """(is moved, fired twice) for the part `name` on `side`."""
    for m, twice in pose:
        motor, got = rules.split(m)
        if motor == name and got == side:
            return True, twice
    return False, False


def _mark(x, y):
    return '<text class="rr-twice" x="%g" y="%g" text-anchor="middle">x2</text>' % (x, y)


def _cls(base, moved):
    return base + (" moved" if moved else "")


def _antenna(side, pose):
    moved, twice = _part("flap", side, pose)
    d = -1 if side == "L" else 1
    x = 80 + d * 16
    tip = (80 + d * (34 if moved else 20), 10 if not moved else 14)
    out = '<g class="%s"><path class="rr-stalk" d="M%g 34 L%g %g"/>' % (_cls("rr-antenna", moved), x, tip[0], tip[1])
    out += _poly("rr-bulb", [(tip[0], tip[1] - 7), (tip[0] + 6, tip[1] + 1), (tip[0], tip[1] + 6), (tip[0] - 6, tip[1] + 1)])
    if twice:
        out += _mark(tip[0] + d * 12, tip[1] + 4)
    return out + "</g>"


def _eye(side, pose):
    moved, twice = _part("wink", side, pose)
    x = 66 if side == "L" else 94
    if moved:
        body = '<path class="rr-lid" d="M%g 55 q8 7 16 0"/>' % (x - 8)
    else:
        body = _poly("rr-eye", [(x - 7, 52), (x - 3, 47), (x + 3, 47), (x + 7, 52), (x + 3, 59), (x - 3, 59)])
    return '<g class="%s">%s%s</g>' % (_cls("rr-eyebox", moved), body, _mark(x + (-14 if side == "L" else 14), 44) if twice else "")


def _head(shape, pose):
    tilt = 0
    twice = False
    for side in ("L", "R"):
        moved, two = _part("tilt", side, pose)
        if moved:
            tilt, twice = (-16 if side == "L" else 16), two
    outlines = (
        [(56, 34), (104, 34), (112, 50), (104, 72), (56, 72), (48, 50)],
        [(60, 30), (100, 30), (112, 44), (110, 72), (50, 72), (48, 44)],
        [(64, 32), (96, 32), (114, 56), (100, 74), (60, 74), (46, 56)],
        [(54, 36), (80, 28), (106, 36), (108, 70), (80, 76), (52, 70)],
    )
    outline = outlines[shape % 4]
    facet = [outline[0], outline[1], (80, 52)]
    inner = _poly("rr-face", outline) + _poly("rr-facet", facet)
    inner += _antenna("L", pose) + _antenna("R", pose) + _eye("L", pose) + _eye("R", pose)
    inner += '<path class="rr-mouth" d="M70 66 h20"/>'
    out = '<g class="%s" transform="rotate(%d 80 72)">%s</g>' % (_cls("rr-head", tilt != 0), tilt, inner)
    return out + (_mark(130, 40) if twice else "")


def _arm(side, pose):
    moved, twice = _part("wave", side, pose)
    d = -1 if side == "L" else 1
    shoulder = 80 + d * 30
    if moved:
        hand = (80 + d * 58, 62)
        points = [(shoulder, 90), (shoulder + d * 8, 84), (hand[0], hand[1] + 6), (hand[0] - d * 8, hand[1] + 12)]
    else:
        hand = (80 + d * 48, 126)
        points = [(shoulder, 88), (shoulder + d * 10, 90), (hand[0] + d * 2, hand[1]), (hand[0] - d * 8, hand[1])]
    claw = [(hand[0], hand[1] - 2), (hand[0] + d * 8, hand[1] + 6), (hand[0] - d * 2, hand[1] + 12), (hand[0] - d * 8, hand[1] + 4)]
    out = '<g class="%s">%s%s' % (_cls("rr-arm", moved), _poly("rr-limb", points), _poly("rr-claw", claw))
    if twice:
        out += _mark(hand[0], hand[1] - 8)
    return out + "</g>"


def _body(pose):
    turn = None
    twice = False
    for side in ("L", "R"):
        moved, two = _part("turn", side, pose)
        if moved:
            turn, twice = side, two
    skew = 0 if turn is None else (-9 if turn == "L" else 9)
    points = [(52 + skew, 80), (108 + skew, 80), (114, 106), (100 - skew, 134), (60 - skew, 134), (46, 106)]
    out = '<g class="%s">' % _cls("rr-body", turn is not None)
    out += _poly("rr-chest", points) + _poly("rr-facet", [points[0], points[1], (80, 108)])
    out += '<circle class="rr-lamp" cx="80" cy="112" r="7"/>'
    if turn:
        d = -1 if turn == "L" else 1
        out += '<path class="rr-turn" d="M%g 144 q%g 14 %g 2"/>' % (80 - d * 30, d * 30, d * 60)
        tip = 80 + d * 30
        out += _poly("rr-arrow", [(tip + d * 8, 140), (tip - d * 4, 141), (tip + d * 2, 152)])
    if twice:
        out += _mark(80, 164)
    return out + "</g>"


def _foot(side, pose):
    moved, twice = _part("step", side, pose)
    d = -1 if side == "L" else 1
    x = 80 + d * 18
    lift = 12 if moved else 0
    leg = _poly("rr-limb", [(x - 5, 132), (x + 5, 132), (x + 4 + d * lift / 2, 158 - lift), (x - 4 + d * lift / 2, 158 - lift)])
    base = x + d * lift / 2
    boot = _poly("rr-boot", [(base - 9, 158 - lift), (base + 9, 158 - lift), (base + 13, 168 - lift), (base - 13, 168 - lift)])
    out = '<g class="%s">%s%s' % (_cls("rr-foot", moved), leg, boot)
    if twice:
        out += _mark(base, 174)
    return out + "</g>"


def robot_svg(hue, shape, pose, label):
    """One robot, posed. `pose` is [(motion, twice), ...]."""
    parts = _foot("L", pose) + _foot("R", pose) + _arm("L", pose) + _arm("R", pose) + _body(pose) + _head(shape, pose)
    return ('<svg class="rr-robot" viewBox="0 0 %d %d" role="img" aria-label="%s" style="--hue:%d" xmlns="http://www.w3.org/2000/svg">%s</svg>'
            % (W, H, label.replace('"', "'"), hue, parts))
