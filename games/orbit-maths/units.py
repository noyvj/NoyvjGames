"""Orbit Maths -- the unit table and dimensional quantities.

A unit has words (what the sheet shows), a scale to the base units (kilograms, metres, seconds), a dimension (mass, length, time) and the base-unit
parts it is built from (used by the lint that insists a conversion is written on the sheet when units are mixed). Plain Python, no DOM."""

from fractions import Fraction

_D = Fraction

# code: (singular, plural, scale to base, (mass, length, time), {base: component unit})
UNITS = {
    "": ("", "", _D(1), (0, 0, 0), {}),
    "parts": ("part", "parts", _D(1), (0, 0, 0), {}),
    "bolts": ("bolt", "bolts", _D(1), (0, 0, 0), {}),
    "clamps": ("clamp", "clamps", _D(1), (0, 0, 0), {}),
    "people": ("person", "people", _D(1), (0, 0, 0), {}),
    "engines": ("engine", "engines", _D(1), (0, 0, 0), {}),
    "orbits": ("orbit", "orbits", _D(1), (0, 0, 0), {}),
    "crates": ("crate", "crates", _D(1), (0, 0, 0), {}),
    "%": ("percent", "percent", _D(1, 100), (0, 0, 0), {}),
    "kg": ("kilogram", "kilograms", _D(1), (1, 0, 0), {"mass": "kg"}),
    "t": ("tonne", "tonnes", _D(1000), (1, 0, 0), {"mass": "t"}),
    "s": ("second", "seconds", _D(1), (0, 0, 1), {"time": "s"}),
    "min": ("minute", "minutes", _D(60), (0, 0, 1), {"time": "min"}),
    "h": ("hour", "hours", _D(3600), (0, 0, 1), {"time": "h"}),
    "d": ("day", "days", _D(86400), (0, 0, 1), {"time": "d"}),
    "cm": ("centimetre", "centimetres", _D(1, 100), (0, 1, 0), {"length": "cm"}),
    "m": ("metre", "metres", _D(1), (0, 1, 0), {"length": "m"}),
    "km": ("kilometre", "kilometres", _D(1000), (0, 1, 0), {"length": "km"}),
    "L": ("litre", "litres", _D(1, 1000), (0, 3, 0), {}),
    "m/s": ("metre per second", "metres per second", _D(1), (0, 1, -1), {"length": "m", "time": "s"}),
    "km/s": ("kilometre per second", "kilometres per second", _D(1000), (0, 1, -1), {"length": "km", "time": "s"}),
    "km/h": ("kilometre per hour", "kilometres per hour", _D(5, 18), (0, 1, -1), {"length": "km", "time": "h"}),
    "m/s2": ("metre per second, each second", "metres per second, each second", _D(1), (0, 1, -2), {"length": "m", "time": "s"}),
    "kg/s": ("kilogram each second", "kilograms each second", _D(1), (1, 0, -1), {"mass": "kg", "time": "s"}),
    "N": ("newton", "newtons", _D(1), (1, 1, -2), {}),
    "kN": ("kilonewton", "kilonewtons", _D(1000), (1, 1, -2), {}),
    "kN/t": ("kilonewton per tonne", "kilonewtons per tonne", _D(1), (0, 1, -2), {}),
}


def scale(code):
    return UNITS[code][2]


def dims(code):
    return UNITS[code][3]


def parts(code):
    return UNITS[code][4]


def word(code, value=None):
    """The unit in words; singular only for exactly one."""
    one, many = UNITS[code][0], UNITS[code][1]
    return one if value is not None and value == 1 else many


def with_word(value_text, code):
    """'45 kilograms', '1 kilogram', '95 percent', '2' for a plain number."""
    if not code:
        return value_text
    try:
        one = Fraction(value_text.replace(" ", "")) == 1
    except (ValueError, ZeroDivisionError):
        one = False
    return value_text + " " + word(code, 1 if one else None)


class Q:
    """A quantity in base units: an exact value and its dimension."""

    __slots__ = ("value", "dim")

    def __init__(self, value, dim=(0, 0, 0)):
        self.value = Fraction(value)
        self.dim = tuple(dim)

    def _same(self, other):
        if self.dim != other.dim:
            raise UnitError("cannot add or compare %s and %s" % (self.dim, other.dim))

    def __add__(self, other):
        self._same(other)
        return Q(self.value + other.value, self.dim)

    def __sub__(self, other):
        self._same(other)
        return Q(self.value - other.value, self.dim)

    def __mul__(self, other):
        return Q(self.value * other.value, tuple(a + b for a, b in zip(self.dim, other.dim)))

    def __truediv__(self, other):
        if other.value == 0:
            raise ZeroDivisionError("division by zero")
        return Q(self.value / other.value, tuple(a - b for a, b in zip(self.dim, other.dim)))

    def __neg__(self):
        return Q(-self.value, self.dim)


class UnitError(ValueError):
    pass


def quantity(value, code):
    return Q(Fraction(value) * scale(code), dims(code))
