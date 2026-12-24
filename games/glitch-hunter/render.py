"""Glitch Hunter -- every picture, drawn here as flat-faceted SVG. A square is 48 units. Nothing is told by colour alone: each object has
its own shape, gates and doors change shape when open, hint squares are numbered and a glitch square gets a double outline and a "!"."""

S = 48


def _poly(points, fill, extra=""):
    return '<polygon points="%s" fill="%s"%s/>' % (" ".join("%g,%g" % p for p in points), fill, extra)


def _text(x, y, text, cls, size):
    return '<text x="%g" y="%g" class="%s" font-size="%g" text-anchor="middle">%s</text>' % (x, y, cls, size, text)


def floor(x, y, odd):
    a, b = ("#2a3142", "#2f374a") if odd else ("#2d3446", "#333b4f")
    return (_poly([(x, y), (x + S, y), (x, y + S)], a) + _poly([(x + S, y), (x + S, y + S), (x, y + S)], b))


def wall(x, y):
    m = 7
    return (_poly([(x, y), (x + S, y), (x + S - m, y + m), (x + m, y + m)], "#8b93a8")
            + _poly([(x + S, y), (x + S, y + S), (x + S - m, y + S - m), (x + S - m, y + m)], "#4c5368")
            + _poly([(x + S, y + S), (x, y + S), (x + m, y + S - m), (x + S - m, y + S - m)], "#3b4154")
            + _poly([(x, y + S), (x, y), (x + m, y + m), (x + m, y + S - m)], "#717991")
            + '<rect x="%g" y="%g" width="%g" height="%g" fill="#5e667d"/>' % (x + m, y + m, S - 2 * m, S - 2 * m))


def exit_tile(x, y):
    return (_poly([(x + 6, y + 6), (x + 42, y + 6), (x + 42, y + 42), (x + 6, y + 42)], "#1f5c4a", ' stroke="#8ff0cb" stroke-width="2"')
            + _text(x + 24, y + 29, "EXIT", "gh-exit", 12))


def door(x, y, opened):
    if opened:
        return (_poly([(x + 3, y + 3), (x + 11, y + 8), (x + 11, y + 40), (x + 3, y + 45)], "#c58f4e")
                + _poly([(x + 45, y + 3), (x + 45, y + 45), (x + 40, y + 45), (x + 40, y + 3)], "#7a5328"))
    return (_poly([(x + 5, y + 3), (x + 43, y + 3), (x + 43, y + 45), (x + 5, y + 45)], "#a8743a", ' stroke="#f0c68a" stroke-width="2"')
            + _poly([(x + 9, y + 7), (x + 39, y + 7), (x + 9, y + 40)], "#b98245")
            + '<circle cx="%g" cy="%g" r="3" fill="#201408"/><rect x="%g" y="%g" width="3" height="8" fill="#201408"/>'
            % (x + 33, y + 24, x + 31.5, y + 25))


def key(x, y, dx=0, dy=0):
    x, y = x + dx, y + dy
    return ('<g stroke="#6b4e0a" stroke-width="1.5" fill="#ffd45e"><circle cx="%g" cy="%g" r="8"/><circle cx="%g" cy="%g" r="3" fill="#2d3446"/>'
            % (x + 17, y + 24, x + 17, y + 24)
            + '<path d="M%g %g h16 v8 h-4 v-4 h-3 v4 h-4 v-4 h-5 z"/></g>' % (x + 24, y + 22))


def box(x, y):
    return (_poly([(x + 7, y + 13), (x + 17, y + 6), (x + 43, y + 6), (x + 33, y + 13)], "#e0b07a")
            + _poly([(x + 33, y + 13), (x + 43, y + 6), (x + 43, y + 34), (x + 33, y + 42)], "#8d6238")
            + _poly([(x + 7, y + 13), (x + 33, y + 13), (x + 33, y + 42), (x + 7, y + 42)], "#bd8a52", ' stroke="#4a3018" stroke-width="1.5"')
            + '<path d="M%g %g l26 29 M%g %g l-26 29" stroke="#4a3018" stroke-width="2" fill="none"/>' % (x + 7, y + 13, x + 33, y + 13))


def plate(x, y, down):
    inset = 11 if down else 9
    return (_poly([(x + inset, y + inset), (x + S - inset, y + inset), (x + S - inset, y + S - inset), (x + inset, y + S - inset)],
                  "#465069" if down else "#76809c", ' stroke="#c6cde0" stroke-width="2"')
            + '<circle cx="%g" cy="%g" r="%g" fill="none" stroke="#c6cde0" stroke-width="2"/>' % (x + 24, y + 24, 6 if down else 9))


def gate(x, y, opened):
    if opened:
        return ('<path d="M%g %g v42 M%g %g v42" stroke="#9fd8ff" stroke-width="5"/>' % (x + 5, y + 3, x + 43, y + 3)
                + '<path d="M%g %g h38" stroke="#9fd8ff" stroke-width="2" stroke-dasharray="3 4"/>' % (x + 5, y + 5))
    bars = "".join('<path d="M%g %g v42" stroke="#9fd8ff" stroke-width="4"/>' % (x + bx, y + 3) for bx in (7, 18, 30, 41))
    return bars + '<path d="M%g %g h38 M%g %g h38" stroke="#4a86ad" stroke-width="4"/>' % (x + 5, y + 14, x + 5, y + 34)


def belt(x, y, direction):
    turn = {"R": 0, "D": 90, "L": 180, "U": 270}[direction]
    chevrons = "".join('<path d="M%g %g l9 12 l-9 12" fill="none" stroke="#f3d36b" stroke-width="4"/>' % (x + cx, y + 12) for cx in (9, 21, 33))
    return ('<g transform="rotate(%d %g %g)">' % (turn, x + 24, y + 24)
            + '<rect x="%g" y="%g" width="48" height="34" fill="#1d212d"/>' % (x, y + 7) + chevrons + "</g>")


def coin(x, y):
    pts = [(x + 24, y + 11), (x + 35, y + 17), (x + 35, y + 30), (x + 24, y + 37), (x + 13, y + 30), (x + 13, y + 17)]
    return _poly(pts, "#f6c945", ' stroke="#6b4e0a" stroke-width="2"') + _text(x + 24, y + 29, "1", "gh-dark", 14)


def drain(x, y):
    return (_poly([(x + 8, y + 10), (x + 40, y + 10), (x + 40, y + 38), (x + 8, y + 38)], "#4b3650", ' stroke="#e0a6ea" stroke-width="2"')
            + '<rect x="%g" y="%g" width="20" height="4" fill="#0e0f16"/>' % (x + 14, y + 17) + _text(x + 24, y + 34, "&#8722;1", "gh-light", 12))


def toll(x, y, price):
    return (_poly([(x + 6, y + 8), (x + 42, y + 8), (x + 38, y + 44), (x + 10, y + 44)], "#59406e", ' stroke="#d9c2f5" stroke-width="2"')
            + _text(x + 24, y + 22, "TOLL", "gh-light", 10) + _text(x + 24, y + 39, str(price), "gh-light", 16))


def tester(x, y, hands):
    out = (_poly([(x + 14, y + 42), (x + 17, y + 22), (x + 31, y + 22), (x + 34, y + 42)], "#e8edf7", ' stroke="#141824" stroke-width="1.5"')
           + _poly([(x + 24, y + 22), (x + 31, y + 22), (x + 34, y + 42), (x + 24, y + 42)], "#b9c2d8")
           + _poly([(x + 17, y + 13), (x + 24, y + 6), (x + 31, y + 13), (x + 28, y + 22), (x + 20, y + 22)], "#ffd9b0",
                   ' stroke="#141824" stroke-width="1.5"'))
    for n in range(hands):
        out += ('<g transform="translate(%g %g) scale(0.45)">' % (x + 2 + 26 * n, y + 24)) + key(-8, -12) + "</g>"
    return out


def outline(x, y, label, cls):
    return ('<g class="%s"><rect x="%g" y="%g" width="44" height="44" fill="none" stroke="#fff" stroke-width="2"/>' % (cls, x + 2, y + 2)
            + '<rect x="%g" y="%g" width="36" height="36" fill="none" stroke="#ff8fd0" stroke-width="3" stroke-dasharray="6 3"/>' % (x + 6, y + 6)
            + '<rect x="%g" y="%g" width="15" height="15" fill="#ff8fd0"/>' % (x + 31, y + 2) + _text(x + 38.5, y + 14, label, "gh-dark", 13) + "</g>")


def room_svg(room, state, hint=(), glitch=(), title="Test room"):
    w, h = room.width, room.height
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" class="gh-room" role="img" aria-label="%s">' % (w * S, h * S, title)]
    weighed = room.weighed(state.you, state.boxes)
    for i in range(w * h):
        x, y = (i % w) * S, (i // w) * S
        out.append(wall(x, y) if i in room.walls else floor(x, y, (i % w + i // w) % 2))
        if i == room.exit:
            out.append(exit_tile(x, y))
        if i in room.belts:
            out.append(belt(x, y, room.belts[i]))
        if i in room.plates:
            out.append(plate(x, y, i == state.you or i in state.boxes))
        if i in room.doors:
            out.append(door(x, y, i in state.doors))
        if i in room.gates:
            out.append(gate(x, y, weighed))
        if i in room.tolls:
            out.append(toll(x, y, room.price))
        if i in room.drains:
            out.append(drain(x, y))
        if i in state.coins:
            out.append(coin(x, y))
        if i in state.keys:
            out.append(key(x, y))
    seen = []
    for b in state.boxes:
        x, y = (b % w) * S, (b // w) * S
        shift = 7 * seen.count(b)                     # two boxes on one square are drawn apart
        seen.append(b)
        out.append('<g transform="translate(%d %d)">%s</g>' % (shift, -shift, box(x, y)))
    out.append(tester((state.you % w) * S, (state.you // w) * S, state.hands))
    for n, square in enumerate(hint, 1):
        out.append(outline((square % w) * S, (square // w) * S, str(n), "gh-hint"))
    for square in glitch:
        out.append(outline((square % w) * S, (square // w) * S, "!", "gh-glitch"))
    out.append("</svg>")
    return "".join(out)


def describe(room, state):
    """The room in words, for screen readers: rows and columns counted from 1 at the top left."""
    def at(i):
        return "row %d column %d" % (i // room.width + 1, i % room.width + 1)

    def listed(name, squares):
        return ["%s at %s." % (name, at(i)) for i in sorted(squares)]

    lines = ["The room is %d wide and %d tall." % (room.width, room.height), "You are at %s." % at(state.you), "Exit at %s." % at(room.exit)]
    lines += listed("Wall", room.walls)
    lines += listed("Key", state.keys) + listed("Box", state.boxes) + listed("Plate", room.plates)
    lines += ["%s at %s." % ("Open door" if i in state.doors else "Shut door", at(i)) for i in sorted(room.doors)]
    lines += listed("Open gate" if room.weighed(state.you, state.boxes) else "Shut gate", room.gates)
    words = {"R": "right", "L": "left", "U": "up", "D": "down"}
    lines += ["Belt going %s at %s." % (words[d], at(i)) for i, d in sorted(room.belts.items())]
    lines += listed("Coin", state.coins) + listed("Coin slot", room.drains) + listed("Toll gate asking %d" % room.price, room.tolls)
    return " ".join(lines)
