"""Fog Rescue chapter 3, The Bog: eight woods (drawn by tools/make_woods.py, hand edits welcome while the tests stay green).

Map letters are listed at the top of wood.py. `par` is the fewest lanterns that bring everyone home (proved by the tests).
"""

WOODS = (
    {"id": "c3w1", "name": "Black Water", "par": 6, "glow": 2, "reach": 2,
     "names": ("pim",),
     "map": ("#f@#.#", ".#..t*", "H.*.*.", ".*#*.#", "#.##.#", "##....")},
    {"id": "c3w2", "name": "Reed Steps", "par": 6, "glow": 2, "reach": 2,
     "names": ("sefa",),
     "map": (".@#*.*", "H.*.*#", "##...o", ".#*##.", "...t.#", "###..#")},
    {"id": "c3w3", "name": "The Sunken Cart", "par": 6, "glow": 3, "reach": 2,
     "names": ("juno",),
     "map": (".*.@.H", ".#*#*.", "t.#..*", "....*.", "##f##.", "######")},
    {"id": "c3w4", "name": "Peat Banks", "par": 7, "glow": 3, "reach": 2,
     "names": ("pim",),
     "map": ("*.*.H#", "##.#.#", "#.*.*#", ".@t#.#", ".##.*.", "#o...f")},
    {"id": "c3w5", "name": "Heron Post", "par": 7, "glow": 2, "reach": 2,
     "names": ("juno", "hollis",),
     "map": ("t.#....", "#*.@.*.", "*.#..t#", "#*#*#.#", "..#.###", "###*.H.")},
    {"id": "c3w6", "name": "The Narrow Plank", "par": 7, "glow": 3, "reach": 2,
     "names": ("sefa",),
     "map": ("...#.H.", ".##o*#*", "...###.", ".#.##f*", "#*.*.@#", "*.#t#.#")},
    {"id": "c3w7", "name": "Mist Pools", "par": 8, "glow": 3, "reach": 2,
     "names": ("pim", "hollis",),
     "map": ("#.*.@..", "t.t#.*.", "#.*###H", "..##.#.", ".#f.*.*", "####.*.")},
    {"id": "c3w8", "name": "The Drowned Gate", "par": 7, "glow": 3, "reach": 3,
     "names": ("corin", "juno",),
     "map": ("f.t.*##", "t##..#H", ".*..@o.", "*..*#.*", "##..#..", "###*##.")},
)
