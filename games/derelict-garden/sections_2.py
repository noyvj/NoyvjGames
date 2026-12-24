"""Derelict Garden -- boards 5 to 8. Written by tools/make_sections.py; proved by tools/place.py in tests/test_sections.py."""

SECTIONS = (
    {
        "number": 5, "name": "Porthole Garden",
        "rows": (".+.#.", "..+..", ".a..b", "c.d+.", ".e..."),
        "beds": "pansy zinnia lemonbalm tomato coriander",
        "pots": "nasturtium",
        "kit": {"lamp": 2, "pipe": 1, "shade": 1, "soil": 1, "vent": 1},
        "answer": {"vent": (9,), "shade": (10,), "soil": (12,), "pipe": (16,), "pot:nasturtium": (18,), "lamp": (19, 22)},
    },
    {
        "number": 6, "name": "Orchard Locker",
        "rows": (".+...", ".....", "+#.a#", "#+b.c", "de.f."),
        "beds": "chard cucumber pea chamomile thyme oregano",
        "pots": "onion",
        "kit": {"lamp": 1, "pipe": 1, "shade": 1, "soil": 3, "vent": 1},
        "answer": {"soil": (5, 12, 24), "shade": (8,), "vent": (9,), "pot:onion": (10,), "pipe": (18,), "lamp": (22,)},
    },
    {
        "number": 7, "name": "Spice Gallery",
        "rows": ("...##.", "#...a.", "..bc.d", "...e.+", "....f.", "+...#+"),
        "beds": "strawberry tarragon lavender pepper pakchoi cornflower",
        "pots": "bean",
        "kit": {"lamp": 1, "pipe": 2, "shade": 1, "soil": 2, "vent": 1},
        "answer": {"soil": (9, 29), "pipe": (11, 22), "vent": (13,), "lamp": (16,), "pot:bean": (23,), "shade": (27,)},
    },
    {
        "number": 8, "name": "Long Trough",
        "rows": ("...a#.", "....b.", "...c..", "#.d.e#", "fg.h##", ".....#"),
        "beds": "mint mustard lettuce cosmos potato basil sunflower marigold",
        "pots": "",
        "kit": {"lamp": 1, "pipe": 2, "shade": 1, "soil": 2, "vent": 1},
        "answer": {"vent": (8,), "pipe": (9, 30), "soil": (16, 31), "shade": (21,), "lamp": (26,)},
    },
)
