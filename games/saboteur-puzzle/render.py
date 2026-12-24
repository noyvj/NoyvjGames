"""Saboteur Puzzle -- code-drawn SVG: the deck plan, the faceted crew busts and the lamp map of cases closed. Text from this module is all our own.

Nothing is told by colour alone: a failure room has a dashed thick wall, a cross and words; a lit lamp is a star, an unlit one a small diamond."""

from crew import CREW, CREW_IDS, FAILURES, ROOMS, SHIFT_NAMES

# room id -> (x, y) of an 85 by 70 box
PLACES = {"engine": (4, 62), "airlock": (93, 12), "cargo": (93, 112), "galley": (182, 12), "bunks": (182, 112), "bridge": (271, 12), "med": (271, 112)}
HUES = ("#7f9bd1", "#c59a6a", "#7fb8a4", "#b58bc0", "#c4807f", "#9aa86a")


def deck_svg(case):
    """`case` is the data dict of a case."""
    scenes = {}
    for k, (r, s) in enumerate(case["scenes"]):
        word = FAILURES[case["failures"][k]][3]
        scenes[case["rooms"][r]] = word + ("" if case["shifts"] == 1 else " (%s)" % SHIFT_NAMES[case["shifts"]][s])
    label = "Deck plan of the Pallas. Rooms in this case: %s. %s" % (
        ", ".join(ROOMS[r] for r in case["rooms"]), " ".join("Failure in the %s: %s." % (ROOMS[r], w) for r, w in scenes.items()))
    out = ['<svg class="sp-deck" viewBox="0 0 360 194" role="img" aria-label="%s">' % label,
           '<path class="sp-hull" d="M2 97 L30 40 L90 4 L320 4 L358 50 L358 144 L320 190 L90 190 L30 154 Z"/>',
           '<line class="sp-corridor" x1="89" y1="97" x2="350" y2="97"/>']
    for room, (x, y) in PLACES.items():
        used = room in case["rooms"]
        cls = "sp-room" + (" sp-scene" if room in scenes else "") + ("" if used else " sp-shut")
        out.append('<polygon class="%s" points="%d,%d %d,%d %d,%d %d,%d %d,%d"/>' % (cls, x + 8, y, x + 85, y, x + 85, y + 62, x + 77, y + 70, x, y + 70))
        out.append('<text class="sp-name%s" x="%d" y="%d" text-anchor="middle">%s</text>' % ("" if used else " sp-shut", x + 43, y + 24, ROOMS[room]))
        if room in scenes:
            first, _, rest = scenes[room].partition(" (")
            out.append('<text class="sp-mark" x="%d" y="%d" text-anchor="middle">&#10006; %s</text>' % (x + 43, y + 43, first))
            if rest:
                out.append('<text class="sp-when" x="%d" y="%d" text-anchor="middle">(%s</text>' % (x + 43, y + 57, rest))
        elif not used:
            out.append('<text class="sp-when sp-shut" x="%d" y="%d" text-anchor="middle">closed</text>' % (x + 43, y + 43))
    out.append("</svg>")
    return "".join(out)


def bust_svg(crew_id):
    """A faceted head and shoulders, different for each of the 24 (hue, hair line and collar). Decorative: the name is always beside it."""
    k = CREW_IDS.index(crew_id)
    hue = HUES[k % len(HUES)]
    top = 6 + (k // 6) * 2
    chin = 30 + (k % 4)
    wide = 11 + (k % 3)
    return ('<svg class="sp-bust" viewBox="0 0 48 48" aria-hidden="true">'
            '<polygon fill="%s" points="4,48 10,37 24,%d 38,37 44,48"/>' % (hue, 34 + k % 3) +
            '<polygon fill="%s" opacity="0.75" points="24,%d %d,14 %d,24 24,%d %d,24 %d,14"/>' % (hue, top, 24 + wide, 24 + wide - 3, chin,
                                                                                                 24 - wide + 3, 24 - wide) +
            '<polygon fill="#000" opacity="0.28" points="24,%d %d,14 24,%d"/>' % (top, 24 - wide, 14 + k % 5) +
            '<polygon fill="#fff" opacity="0.18" points="24,%d %d,14 %d,24 24,%d"/></svg>' % (top, 24 + wide, 24 + wide - 3, chin))


def lamp_svg(chapters, closed):
    """`chapters` is cases.CHAPTERS: one row of eight lamps each."""
    total = sum(len(c[2]) for c in chapters)
    out = ['<svg class="sp-lamps" viewBox="0 0 360 %d" role="img" aria-label="Deck lamps: %d of %d cases closed.">' % (
        len(chapters) * 20 + 4, len(closed), total)]
    for row, chapter in enumerate(chapters):
        y = 12 + row * 20
        for n, case in enumerate(chapter[2]):
            x = 40 + n * 40
            if case["id"] in closed:
                pts = [(0, -8), (2, -2), (8, 0), (2, 2), (0, 8), (-2, 2), (-8, 0), (-2, -2)]
            else:
                pts = [(0, -3), (3, 0), (0, 3), (-3, 0)]
            out.append('<polygon class="%s" points="%s"/>' % ("sp-lamp lit" if case["id"] in closed else "sp-lamp",
                                                               " ".join("%d,%d" % (x + dx, y + dy) for dx, dy in pts)))
    out.append("</svg>")
    return "".join(out)


def crew_job(crew_id):
    return CREW[crew_id]["job"]
