"""Night Cameras -- the cast: fourteen invented regulars of Hollis Cold Annex (and one draught).

`can` is what a member can do to things: hands, key, paws, fly (a drone's downwash). The draught is not a walker: it has no schedule and only moves light
things. `habit` changes how a walker may move (see solver.py): "lingers" stays at least two frames in every room, "rolls" never waits."""

PEOPLE = {
    "nadia": {"name": "Nadia", "role": "night cleaner", "can": ("hands", "key"), "habit": "lingers", "colour": "#7fd6c2", "shape": "person"},
    "oskar": {"name": "Oskar", "role": "courier", "can": ("hands",), "habit": "", "colour": "#f2b56b", "shape": "person"},
    "soot": {"name": "Soot", "role": "the annex cat", "can": ("paws",), "habit": "", "colour": "#c9c3d9", "shape": "cat"},
    "tug": {"name": "Tug", "role": "maintenance robot", "can": ("hands",), "habit": "rolls", "colour": "#9fc4ff", "shape": "robot"},
    "marta": {"name": "Marta", "role": "records clerk working late", "can": ("hands", "key"), "habit": "", "colour": "#f4a6c0", "shape": "person"},
    "ivo": {"name": "Ivo", "role": "relief guard", "can": ("hands", "key"), "habit": "", "colour": "#b6d67f", "shape": "person"},
    "bea": {"name": "Bea", "role": "vending restocker", "can": ("hands",), "habit": "", "colour": "#ffd86b", "shape": "person"},
    "haru": {"name": "Haru", "role": "electrician on call", "can": ("hands", "key"), "habit": "", "colour": "#ff9d7a", "shape": "person"},
    "sunniva": {"name": "Sunniva", "role": "caretaker who lives upstairs", "can": ("hands", "key"), "habit": "", "colour": "#d7b3ff", "shape": "person"},
    "femi": {"name": "Femi", "role": "pest controller", "can": ("hands",), "habit": "", "colour": "#8fd98f", "shape": "person"},
    "lennart": {"name": "Lennart", "role": "window cleaner", "can": ("hands",), "habit": "", "colour": "#86d3ee", "shape": "person"},
    "quill": {"name": "Quill", "role": "delivery drone", "can": ("fly",), "habit": "", "colour": "#e8e8e8", "shape": "drone"},
    "dot": {"name": "Dot", "role": "a resident pigeon", "can": ("paws",), "habit": "", "colour": "#b9b4a8", "shape": "bird"},
    "draught": {"name": "The draught", "role": "moving air", "can": ("draught",), "habit": "air", "colour": "#a8c8d8", "shape": "draught"},
}

# What a thing needs before someone can change it: any one of these abilities.
NEEDS = {
    "key": ("key",),
    "hands": ("hands",),
    "any": ("hands", "paws"),
    "light": ("hands", "paws", "fly", "draught"),
}

NEED_WORDS = {
    "key": "Needs a key.",
    "hands": "Needs hands.",
    "any": "Hands or paws could do it.",
    "light": "Light enough for hands, paws, a drone's downwash or a draught.",
}

HABIT_WORDS = {
    "": "Waits or walks one room per frame.",
    "lingers": "Stays at least two frames in every room.",
    "rolls": "Never waits: moves to a next room every frame.",
    "air": "Only stirs light things. It does not walk.",
}


def name(who):
    return PEOPLE[who]["name"]


def can_change(who, need):
    return any(ability in NEEDS[need] for ability in PEOPLE[who]["can"])
