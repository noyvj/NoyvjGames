"""Fog Rescue chapter 2, The Orchard: eight woods (drawn by tools/make_woods.py, hand edits welcome while the tests stay green).

Map letters are listed at the top of wood.py. `par` is the fewest lanterns that bring everyone home (proved by the tests).
"""

WOODS = (
    {"id": "c2w1", "name": "The Owl's Gate", "par": 4, "glow": 2, "reach": 4,
     "names": (),
     "map": ("...H#", "#...*", "##*##", "#..o*", "#..@.")},
    {"id": "c2w2", "name": "Windfall Rows", "par": 3, "glow": 2, "reach": 3,
     "names": (),
     "map": (".*f.H", "#.#@.", ".*.#.", "#.#o*", "..##.")},
    {"id": "c2w3", "name": "Cider Shed", "par": 5, "glow": 3, "reach": 3,
     "names": ("nell",),
     "map": (".#.*..", "H..#t.", "..@###", "*.o*..", ".*####")},
    {"id": "c2w4", "name": "The Ladder Tree", "par": 5, "glow": 3, "reach": 3,
     "names": ("ivo",),
     "map": ("..*o*#", "..#.##", ".f#@..", "###.t*", "*..H.#")},
    {"id": "c2w5", "name": "Bee Boles", "par": 6, "glow": 3, "reach": 3,
     "names": ("corin",),
     "map": ("..##*.", "#.#f..", "t*.#*.", "...@o#", "*##..H", "...#*#")},
    {"id": "c2w6", "name": "Pear Walk", "par": 6, "glow": 3, "reach": 3,
     "names": ("nell",),
     "map": (".#.*##", "..*#t.", "##.*..", "*.o##.", "..@o.#", "#..*.H")},
    {"id": "c2w7", "name": "Scarecrow Corner", "par": 6, "glow": 3, "reach": 3,
     "names": ("sefa",),
     "map": ("#...#H", "#.#*..", "*f*o#*", ".t#@#.", ".#...*", "...#.#")},
    {"id": "c2w8", "name": "The Old Press", "par": 7, "glow": 3, "reach": 3,
     "names": ("corin", "nell",),
     "map": ("..@..#", "H.#*ft", ".*#o..", "#.##..", "#*..t#", "*..*##")},
)
