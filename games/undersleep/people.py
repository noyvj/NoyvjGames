"""The cast. Five authored characters and "you", who starts from one of three presets and is then made your own."""

from curve import WAKE_BY_CHRONOTYPE

CAST = {
    "you": {"name": "Sunny", "chronotype": "neither", "ceiling": 0, "likes": (), "dislikes": (),
            "blurb": "That is you: pick a starting preset, then make them feel like you.",
            "look": {"hair": 0, "hair_colour": 1, "skin": 2, "top": 0, "extra": 0}, "day": "gentle", "pet": "none"},
    "juno": {"name": "Juno", "chronotype": "lark", "ceiling": 4, "likes": ("friends", "exercise"), "dislikes": ("rest",),
             "blurb": "Keeps making plans. Owns four calendars and reads one of them.",
             "look": {"hair": 3, "hair_colour": 3, "skin": 1, "top": 1, "extra": 1}, "day": "busy", "pet": "none"},
    "teddy": {"name": "Teddy", "chronotype": "neither", "ceiling": -10, "likes": ("hobby", "rest", "cook"), "dislikes": ("errands",),
              "blurb": "A happy homebody. Small reserves, excellent blanket.",
              "look": {"hair": 1, "hair_colour": 0, "skin": 3, "top": 2, "extra": 2}, "day": "cosy", "pet": "cat"},
    "bram": {"name": "Bram", "chronotype": "owl", "ceiling": 0, "likes": ("cook", "bath", "hobby"), "dislikes": ("meeting",),
             "blurb": "Bakes on the night shift and knows every fox in town by sight.",
             "look": {"hair": 2, "hair_colour": 4, "skin": 4, "top": 3, "extra": 0}, "day": "cosy", "pet": "fish"},
    "ines": {"name": "Ines", "chronotype": "lark", "ceiling": 0, "likes": ("walk", "meal"), "dislikes": ("scroll",),
             "blurb": "Up before the birds, mildly smug about it, grows everything from seed.",
             "look": {"hair": 4, "hair_colour": 2, "skin": 0, "top": 4, "extra": 3}, "day": "gentle", "pet": "bird"},
    "mags": {"name": "Mags", "chronotype": "lark", "ceiling": -6, "likes": ("friends", "walk", "rest"), "dislikes": ("commute",),
             "blurb": "Next door. Knits, keeps the radio on, always has a spare jumper.",
             "look": {"hair": 5, "hair_colour": 5, "skin": 2, "top": 5, "extra": 2}, "day": "gentle", "pet": "dog"},
}
ORDER = list(CAST)

PRESETS = {
    "homebody": {"label": "Homebody", "chronotype": "neither", "ceiling": -6, "likes": ("hobby", "rest"), "dislikes": (),
                 "blurb": "Small reserves, big love of staying in.", "day": "cosy"},
    "planner": {"label": "Planner", "chronotype": "lark", "ceiling": 4, "likes": ("friends", "exercise"), "dislikes": (),
                "blurb": "Full of ideas, mostly involving other people.", "day": "busy"},
    "owl": {"label": "Night owl", "chronotype": "owl", "ceiling": 0, "likes": ("cook", "hobby"), "dislikes": (),
            "blurb": "Comes alive when the lamps go on.", "day": "gentle"},
}

# (kind, minutes after waking, length). The night's sleep ends at the wake time.
TEMPLATES = {
    "gentle": ("A gentle day", [("sleep", -480, 480), ("meal", 15, 45), ("walk", 75, 30), ("work", 120, 240), ("meal", 360, 45),
                                ("work", 420, 180), ("friends", 660, 120), ("meal", 795, 45), ("rest", 870, 60)]),
    "busy": ("A busy day", [("sleep", -450, 450), ("meal", 0, 45), ("work", 60, 300), ("meal", 360, 45), ("work", 420, 210),
                            ("exercise", 660, 60), ("meal", 735, 45), ("hobby", 795, 90)]),
    "cosy": ("A cosy day in", [("sleep", -540, 540), ("meal", 30, 45), ("hobby", 120, 90), ("walk", 240, 30), ("meal", 300, 45),
                               ("work", 390, 180), ("cook", 660, 60), ("rest", 750, 90)]),
}


def wake_of(chronotype):
    return WAKE_BY_CHRONOTYPE[chronotype]


def template_plan(name, wake, allowed=None):
    """A built-in day around a wake time. Blocks the player has not unlocked are left out."""
    blocks = []
    for kind, offset, length in TEMPLATES[name][1]:
        if allowed is None or kind in allowed:
            blocks.append([kind, (wake + offset) % 1440 // 15 * 15, length])
    return blocks
