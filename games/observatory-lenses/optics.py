"""The tube. No DOM. A ray is a height and a slope, both exact fractions. At each slot the lens there (if any) bends the ray, then the ray
travels one column. A focusing lens bends a ray towards the middle line by its height divided by the lens's focal length; a spreading lens bends
it away; a wedge tips every ray by the same half step."""

from fractions import Fraction

WALL = 4
HALF = Fraction(1, 2)
# kind: (name, focal length or None, tip)
LENSES = {
    "s": ("soft gathering lens", 4, 0),
    "g": ("strong gathering lens", 2, 0),
    "n": ("soft spreading lens", -4, 0),
    "u": ("up wedge", None, HALF),
    "d": ("down wedge", None, -HALF),
}


def number(text):
    """Heights and slopes are written in levels.py as "3/2"."""
    return Fraction(text)


def bend(kind, height, slope):
    if not kind:
        return slope
    _, focal, tip = LENSES[kind]
    return slope - height / focal if focal else slope + tip


def trace(level, slots):
    """Both rays through the tube: ([top points], [bottom points], end slopes, why it failed or ""). A point is a height per column boundary."""
    rays = [[number(level["beam"][i][0]), number(level["beam"][i][1])] for i in (0, 1)]
    points = [[rays[0][0]], [rays[1][0]]]
    for column in range(len(slots)):
        for ray in rays:
            ray[1] = bend(slots[column], ray[0], ray[1])
            ray[0] += ray[1]
        for i in (0, 1):
            points[i].append(rays[i][0])
        x = column + 1
        gap = level["stops"].get(str(x))
        for i, ray in enumerate(rays):
            name = ("top", "lower")[i]
            if abs(ray[0]) > WALL:
                return points[0], points[1], [r[1] for r in rays], "The %s ray hits the wall of the tube at column %d." % (name, x)
            if gap and not gap[0] <= ray[0] <= gap[1]:
                return points[0], points[1], [r[1] for r in rays], "The %s ray is stopped by the ring at column %d." % (name, x)
    return points[0], points[1], [r[1] for r in rays], ""


def checks(level, slots):
    """[(rule in words, kept or not)] for the rays as they arrive; the last column is the sensor."""
    top, bottom, slopes, why = trace(level, slots)
    low, high = level["sensor"]
    arrived = not why
    out = [("Both rays reach the sensor between %d and %d." % (low, high), arrived and all(low <= p[-1] <= high for p in (top, bottom)))]
    if level.get("point"):
        out.append(("The two rays meet at one point on the sensor.", arrived and top[-1] == bottom[-1]))
    if level.get("straight"):
        out.append(("The two rays arrive running side by side (the same slope).", arrived and slopes[0] == slopes[1]))
    if level["stops"]:
        out.append(("The rays pass through every ring.", arrived))
    return out


def lands(level, slots):
    return all(ok for _, ok in checks(level, slots))


def fits(level, slots):
    """No more of any lens than the tray holds."""
    return all(slots.count(kind) <= level["tray"].get(kind, 0) for kind in LENSES)


def arrangements(level, size):
    """Every way of putting the tray's lenses (or nothing) into `size` slots."""
    left = dict(level["tray"])
    slots = []

    def walk():
        if len(slots) == size:
            yield list(slots)
            return
        slots.append("")
        yield from walk()
        slots.pop()
        for kind in sorted(left):
            if left[kind]:
                left[kind] -= 1
                slots.append(kind)
                yield from walk()
                slots.pop()
                left[kind] += 1

    yield from walk()


def solutions(level):
    return [slots for slots in arrangements(level, level["slots"]) if lands(level, slots)]


def used(slots):
    return sum(1 for kind in slots if kind)


def height_words(value):
    whole, part = divmod(abs(value.numerator), value.denominator)
    text = str(whole) if not part else ("%d %d/%d" % (whole, part, value.denominator) if whole else "%d/%d" % (part, value.denominator))
    return "-" + text if value < 0 else text
