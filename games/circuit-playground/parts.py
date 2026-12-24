"""Circuit Playground -- the 14 part types: their terminals, values and names. Plain data, no DOM, no clock, no randomness.

"wire" is a part type too (the Parts Drawer counts it), but it is drawn between terminals instead of taking a space on the board."""

E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
RESISTANCES = tuple(v * m for m in (1, 10, 100, 1000) for v in E12) + (100000,)
BATTERY_VOLTS = ("1.5", "5", "9", "12")
LAMP_RATINGS = (3, 6, 9, 12)                     # volts; each draws 30 mA at its rating
LED_COLOURS = ("red", "yellow", "green", "blue")
LED_DROP = {"red": "1.8", "yellow": "2", "green": "2.1", "blue": "3"}
CAPACITANCES = (100, 220, 470, 1000)             # microfarads
POT_TOTALS = (1000, 10000, 100000)

# type: (name, terminals, values or None, default value)
TYPES = {
    "wire": ("Wire", (), None, None),
    "battery": ("Battery", ("a", "b"), BATTERY_VOLTS, "9"),
    "resistor": ("Resistor", ("a", "b"), RESISTANCES, 330),
    "lamp": ("Lamp", ("a", "b"), LAMP_RATINGS, 9),
    "led": ("LED", ("a", "b"), LED_COLOURS, "red"),
    "switch": ("Switch", ("a", "b"), None, None),
    "button": ("Push button", ("a", "b"), None, None),
    "pot": ("Potentiometer", ("a", "w", "b"), POT_TOTALS, 1000),
    "capacitor": ("Capacitor", ("a", "b"), CAPACITANCES, 1000),
    "diode": ("Diode", ("a", "b"), None, None),
    "ground": ("Ground", ("a",), None, None),
    "voltmeter": ("Voltmeter", ("a", "b"), None, None),
    "ammeter": ("Ammeter", ("a", "b"), None, None),
    "buzzer": ("Buzzer-lamp", ("a", "b"), None, None),
}
ORDER = tuple(TYPES)                             # the drawer order
PLACEABLE = tuple(t for t in ORDER if t != "wire")
SLOTS = 24                                       # the board limit: one part per space
BUZZER_VOLTS = 9
SWITCHES = ("switch", "button")


def name(kind):
    return TYPES[kind][0]


def terminals(kind):
    return TYPES[kind][1]


def values(kind):
    return TYPES[kind][2]


def default(kind):
    return TYPES[kind][3]


def terminal_name(kind, t):
    if kind == "battery":
        return "plus end" if t == "a" else "minus end"
    if kind in ("led", "diode"):
        return "arrow tail (anode)" if t == "a" else "bar end (cathode)"
    if kind == "ground":
        return "pin"
    if t == "w":
        return "middle pin (wiper)"
    return "end 1" if t == "a" else "end 2"


def value_text(kind, value):
    if kind == "battery":
        return value + " V"
    if kind == "resistor" or kind == "pot":
        return ohms(value)
    if kind == "lamp":
        return "%d V lamp" % value
    if kind == "led":
        return value
    if kind == "capacitor":
        return "%d \u00b5F" % value
    return ""


def ohms(value):
    if value >= 1000000:
        return "%g M\u03a9" % (value / 1000000.0)
    if value >= 1000:
        return "%g k\u03a9" % (value / 1000.0)
    return "%g \u03a9" % value


BAND_COLOURS = ("black", "brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white")


def bands(value):
    """The first three colour bands of a resistor: two digits and how many zeros follow."""
    digits = str(value)
    if len(digits) < 2:
        return ""
    zeros = len(digits) - 2
    return ", ".join(BAND_COLOURS[d] for d in (int(digits[0]), int(digits[1]), zeros))
