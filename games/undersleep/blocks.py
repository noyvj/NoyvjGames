"""The things a day can be filled with. Rates are per hour. `best` is a window of clock hours on a neutral clock (it moves with the body clock)."""

STEP = 15

# kind: label, icon, default, shortest, longest, energy, mood, output, goodwill, focus?, best window, colour, pattern
_ROWS = [
    ("sleep", "Sleep", "\U0001f319", 480, 60, 720, 0, 0, 0, 0, False, (23, 7), "#5b6fb0", "waves"),
    ("nap", "Nap", "\U0001f4a4", 30, 15, 90, 0, 1, 0, 0, False, (13, 15), "#7a86c4", "waves"),
    ("work", "Work", "\U0001f4bb", 240, 60, 600, -5, -0.5, 4, 0, True, (9, 12), "#c78f4a", "stripes"),
    ("deep", "Deep work", "\U0001f9e9", 120, 60, 240, -7, -1, 7, 0, True, (9, 12), "#c2703f", "stripes"),
    ("meeting", "Meeting", "\U0001f4ac", 60, 30, 180, -6, -1, 4, 1, True, (10, 12), "#b7894f", "stripes"),
    ("meal", "Meal", "\U0001f35c", 45, 15, 90, 7, 4, 0, 0, False, None, "#6ea46a", "dots"),
    ("exercise", "Exercise", "\U0001f3c3", 60, 30, 120, -8, 7, 0, 0.5, False, (16, 19), "#3f9d8f", "cross"),
    ("friends", "Friends", "\U0001f46b", 120, 30, 360, -3, 6, 0, 3, False, (17, 21), "#c76a86", "dots"),
    ("hobby", "Hobby", "\U0001f3a8", 90, 30, 300, -1, 5, 0, 1, False, (18, 21), "#9a6cc0", "dots"),
    ("walk", "Daylight walk", "\U0001f333", 30, 15, 90, 3, 9, 0, 0, False, (7, 10), "#7fae4f", "cross"),
    ("rest", "Cozy rest", "\U0001f9f6", 60, 15, 240, 5, 3, 0, 0, False, None, "#8c7a68", "plain"),
    ("errands", "Errands", "\U0001f9fa", 60, 15, 180, -4, -1, 2, 0, False, (10, 16), "#8f8f64", "plain"),
    ("commute", "Commute", "\U0001f68c", 30, 15, 90, -3, -2, 0, 0, False, None, "#6f7482", "plain"),
    ("scroll", "Doomscroll", "\U0001f4f1", 60, 15, 240, -4, 2, 0, 0, False, None, "#7d5f8f", "stripes"),
    ("cook", "Cook together", "\U0001f373", 60, 30, 120, -2, 5, 0, 2.5, False, (17, 19), "#a8763c", "dots"),
    ("bath", "Long bath", "\U0001f6c1", 45, 30, 90, 7, 6, 0, 0, False, (19, 22), "#4f8fb0", "waves"),
]

_KEYS = ("label", "icon", "default", "shortest", "longest", "energy", "mood", "output", "goodwill", "focus", "best", "colour", "pattern")
BLOCKS = {row[0]: dict(zip(_KEYS, row[1:])) for row in _ROWS}
ORDER = [row[0] for row in _ROWS]
LOCKED_UNTIL_BOUGHT = ("deep", "meeting", "cook", "bath")
PRODUCTIVE = ("work", "deep", "meeting", "errands")
SOCIAL = ("friends", "cook")
KIND_PLEASANT = ("friends", "hobby", "walk", "rest", "cook", "bath")


def clock(minutes):
    minutes = int(minutes) % 1440
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def lasting(minutes):
    hours, rest = divmod(int(minutes), 60)
    if not hours:
        return "%d min" % rest
    return "%d h %02d min" % (hours, rest) if rest else "%d h" % hours
