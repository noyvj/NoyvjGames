"""Derelict Garden -- boards 9 to 12. Written by tools/make_sections.py; proved by tools/place.py in tests/test_sections.py."""

SECTIONS = (
    {
        "number": 9, "name": "Hull Greenhouse",
        "rows": (".a.b..", "c#d.e#", "..#f..", "#.#.g.", "##.#.h", "#...i."),
        "beds": "spinach rosemary rivet_clover lamp_lily chives verdigris_bell radish hull_moss drift_fern",
        "pots": "",
        "kit": {"lamp": 1, "pipe": 3, "shade": 1, "soil": 2, "vent": 2},
        "answer": {"soil": (0, 16), "pipe": (2, 21, 28), "lamp": (9,), "vent": (12, 33), "shade": (35,)},
    },
    {
        "number": 10, "name": "Observation Deck",
        "rows": ("...##a.", "#.b.c..", "...d+.#", "...#..+", ".+.e..f", "..g.#..", "#h.+..."),
        "beds": "lamp_lily airlock_orchid hull_moss ballast_bulb dill porthole_poppy parsley carrot",
        "pots": "coil_vine static_thistle",
        "kit": {"lamp": 2, "pipe": 3, "shade": 1, "soil": 3, "vent": 1},
        "answer": {"pipe": (2, 12, 38), "lamp": (6, 32), "shade": (10,), "soil": (16, 19, 36), "pot:coil_vine": (18,), "pot:static_thistle": (29,), "vent": (30,)},
    },
    {
        "number": 11, "name": "Signal Atrium",
        "rows": ("..a.bc.", ".d.e###", "..++...", ".#.....", "...f...", "..#..g#", "+h.ij.."),
        "beds": "copper_cress basil gyro_daisy tidewater_cap drift_fern signal_reed cosmos pansy kale thyme",
        "pots": "bulkhead_ivy",
        "kit": {"lamp": 2, "pipe": 3, "shade": 3, "soil": 2, "vent": 1},
        "answer": {"soil": (1, 44), "pipe": (3, 7, 38), "lamp": (6, 47), "shade": (9, 24, 36), "pot:bulkhead_ivy": (17,), "vent": (33,)},
    },
    {
        "number": 12, "name": "Heart of the Ship",
        "rows": ("#.#.+a.", "....b.c", "+..#.d.", "..e.f.g", "..#h.i.", ".+...j.", ".#...+#"),
        "beds": "zinnia gasket_rose cucumber tomato mint verdigris_bell keel_blossom chard quiet_tulip sage",
        "pots": "nebula_nettle moss_lantern",
        "kit": {"lamp": 3, "pipe": 2, "shade": 1, "soil": 3, "vent": 1},
        "answer": {"pot:moss_lantern": (4,), "lamp": (6, 18, 41), "soil": (10, 20, 34), "pipe": (12, 24), "vent": (26,), "shade": (32,), "pot:nebula_nettle": (47,)},
    },
)
