"""Lexis side room -- the sketch page (R4-PX-29): a rough pencil drawing of each people, added to the crew
notebook once their world has answered. The strokes live here; the page shakes them a little as it draws.
Original beings, none borrowed from any other story.
"""

ID, TITLE, NEEDS = "sketches", "Sketch page", None
BLURB = "Pencil sketches of who was on the other end, one for each world that has answered."


def _ring(cx, cy, rx, ry, sides=10):
    from math import cos, pi, sin
    return [(round(cx + rx * cos(2 * pi * i / sides)), round(cy + ry * sin(2 * pi * i / sides))) for i in range(sides + 1)]


# (planet, name, the note under it, strokes as lists of points in a 100 by 100 box)
PEOPLE = (
    ("pulse", "The beacon keepers", "Nobody was home. This is Pell's guess from the shape of the chairs.",
     (_ring(50, 24, 12, 14), [(50, 38), (50, 70)], [(50, 46), (30, 60), (28, 74)], [(50, 46), (70, 60), (72, 74)],
      [(50, 70), (38, 94)], [(50, 70), (62, 94)], [(44, 22), (47, 22)], [(53, 22), (56, 22)])),
    ("compound", "The market folk", "Four arms, which explains the speed of service.",
     (_ring(50, 44, 24, 30, 12), _ring(42, 34, 3, 3, 6), _ring(58, 34, 3, 3, 6), [(30, 40), (10, 30), (12, 20)],
      [(70, 40), (90, 30), (88, 20)], [(28, 56), (12, 70)], [(72, 56), (88, 70)], [(40, 74), (36, 92), (28, 92)],
      [(60, 74), (64, 92), (72, 92)], [(42, 56), (50, 60), (58, 56)])),
    ("bridge", "The station clerks", "Very upright. Each one carries something to tap.",
     ([(34, 94), (38, 34), (62, 34), (66, 94), (34, 94)], _ring(50, 20, 16, 11), [(42, 20), (58, 20)],
      [(38, 50), (20, 62), (26, 74)], [(62, 50), (78, 56)], [(76, 46), (90, 46), (90, 66), (76, 66), (76, 46)],
      [(50, 34), (50, 94)])),
    ("tally", "The moon sitters", "They fold up when they are thinking, which is mostly.",
     (_ring(50, 64, 30, 24, 14), _ring(50, 30, 10, 10), [(46, 28), (47, 28)], [(53, 28), (54, 28)],
      [(30, 70), (50, 82), (70, 70)], [(34, 84), (22, 94), (40, 92)], [(66, 84), (78, 94), (60, 92)],
      [(44, 20), (38, 8)], [(56, 20), (62, 8)])),
    ("turning", "The turners", "No front that anyone could find. Dov drew both.",
     (_ring(50, 50, 18, 18, 12), [(50, 32), (50, 8), (62, 14)], [(68, 50), (92, 50), (86, 62)],
      [(50, 68), (50, 92), (38, 86)], [(32, 50), (8, 50), (14, 38)], _ring(50, 50, 6, 6, 8))),
)


def progress(ctx):
    return sum(1 for p in PEOPLE if ctx.state.contact.get(p[0])), len(PEOPLE)


def view(ctx):
    return {"people": [{"name": name, "note": note, "strokes": [[list(point) for point in s] for s in strokes]}
                       if ctx.state.contact.get(planet) else {"name": "An empty page", "note": "Waiting for planet %d." % n}
                       for n, (planet, name, note, strokes) in enumerate(PEOPLE, 1)]}


def act(ctx, op, request):
    return None
