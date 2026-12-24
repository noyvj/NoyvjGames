"""Derelict Garden -- boards 1 to 4. Written by tools/make_sections.py; proved by tools/place.py in tests/test_sections.py."""

SECTIONS = (
    {
        "number": 1, "name": "Seedling Bay",
        "rows": ("...#", "...a", ".b.#", ".cd."),
        "beds": "carrot thyme mint basil",
        "pots": "",
        "kit": {"lamp": 1, "pipe": 2, "soil": 1},
        "answer": {"soil": (6,), "lamp": (10,), "pipe": (12, 15)},
    },
    {
        "number": 2, "name": "Galley Beds",
        "rows": ("..a.", ".b.c", "..d.", "...e"),
        "beds": "lettuce sunflower spinach parsley marigold",
        "pots": "",
        "kit": {"lamp": 1, "pipe": 1, "soil": 2},
        "answer": {"soil": (1, 9), "pipe": (6,), "lamp": (13,)},
    },
    {
        "number": 3, "name": "Stern Planter",
        "rows": (".a.#.", "..b..", "...c.", ".de..", ".##.."),
        "beds": "chives tomato pea rosemary calendula",
        "pots": "",
        "kit": {"lamp": 2, "pipe": 1, "soil": 1, "vent": 1},
        "answer": {"lamp": (2, 18), "soil": (6,), "vent": (11,), "pipe": (12,)},
    },
    {
        "number": 4, "name": "Shaded Walk",
        "rows": (".a#..", ".....", ".b.c.", "..d.#", ".e.f."),
        "beds": "sage radish dill kale rocket watercress",
        "pots": "",
        "kit": {"lamp": 1, "pipe": 2, "shade": 1, "soil": 1, "vent": 1},
        "answer": {"lamp": (0,), "vent": (3,), "pipe": (6, 18), "soil": (16,), "shade": (22,)},
    },
)
