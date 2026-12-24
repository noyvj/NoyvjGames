"""Fog Rescue chapter 1, The Edge: eight woods (drawn by tools/make_woods.py, hand edits welcome while the tests stay green).

Map letters are listed at the top of wood.py. `par` is the fewest lanterns that bring everyone home (proved by the tests).
"""

WOODS = (
    {"id": "c1w1", "name": "The First Lantern", "par": 3, "glow": 3, "reach": 3,
     "names": (),
     "map": ("#.##f", "...*.", "H.@.#", ".*...")},
    {"id": "c1w2", "name": "The Tinker's Path", "par": 3, "glow": 3, "reach": 3,
     "names": ("bryn",),
     "map": ("#..#t", "...*.", "..*.#", "H#.@.")},
    {"id": "c1w3", "name": "Two Under the Birches", "par": 4, "glow": 3, "reach": 3,
     "names": ("odile",),
     "map": ("*.H.#", "....#", "t#*#.", "@..f.", "#.*..")},
    {"id": "c1w4", "name": "Ditch and Stile", "par": 4, "glow": 3, "reach": 3,
     "names": ("tam",),
     "map": ("##...", "H.#..", "#.t*.", ".*#..", "@.*#f")},
    {"id": "c1w5", "name": "The Split Oak", "par": 5, "glow": 3, "reach": 3,
     "names": ("mags",),
     "map": ("@..H#.", "t#*..*", ".#....", "..#*#*", "#.#f..")},
    {"id": "c1w6", "name": "Frost Hollow", "par": 5, "glow": 3, "reach": 3,
     "names": ("bryn",),
     "map": ("##..t.", "#..##*", "#.*.*.", "f.#*..", "..@..H")},
    {"id": "c1w7", "name": "The Long Hedge", "par": 6, "glow": 3, "reach": 3,
     "names": ("tam", "odile",),
     "map": (".#....", "t##*#.", ".*..*#", "##.*..", "t@...H")},
    {"id": "c1w8", "name": "Last Field Before Town", "par": 6, "glow": 3, "reach": 3,
     "names": ("mags", "ivo",),
     "map": ("t#.#t#", ".#.@..", "*....*", "##*.#.", ".#..*.", ".H.#f.")},
)
