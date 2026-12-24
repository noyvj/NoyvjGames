"""Fog Rescue chapter 5, The Heart of the Wood: eight woods (drawn by tools/make_woods.py, hand edits welcome while the tests stay green).

Map letters are listed at the top of wood.py. `par` is the fewest lanterns that bring everyone home (proved by the tests).
"""

WOODS = (
    {"id": "c5w1", "name": "Where the Roads Meet", "par": 6, "glow": 3, "reach": 3,
     "names": ("corin",),
     "map": (".H..#.t", "x.@..*.", "*f.#*#l", "..*#...", "*o####.", "#*....#")},
    {"id": "c5w2", "name": "The Hollow Crown", "par": 7, "glow": 3, "reach": 3,
     "names": ("bryn",),
     "map": ("...*#H.", ".*.t*.#", "*.@##*o", "f#x#.#.", ".*...l.", "#.##.#.")},
    {"id": "c5w3", "name": "Moss Stair", "par": 7, "glow": 3, "reach": 3,
     "names": ("odile",),
     "map": (".l##...", ".*##*.#", "..*..##", ".@f##t*", ".#o#x*.", "..*.*.H")},
    {"id": "c5w4", "name": "The Deep Ring", "par": 8, "glow": 3, "reach": 3,
     "names": ("pim",),
     "map": ("f.l###.", "*..#*.H", "#*x..*#", "*.#@...", ".##o#*.", "#.t*..#")},
    {"id": "c5w5", "name": "Five Lights", "par": 9, "glow": 3, "reach": 3,
     "names": ("corin",),
     "map": ("xo*.H.#", "*###..#", "...#.##", "#*..*.#", "f..*...", "*..#*.l", ".#@..#t")},
    {"id": "c5w6", "name": "The Quiet Choir", "par": 8, "glow": 3, "reach": 3,
     "names": ("mags", "ivo",),
     "map": ("##.##H.", ".*..*.*", "..#*.xo", "@.*#t*.", ".*..###", "#..t#.#", "f..l..#")},
    {"id": "c5w7", "name": "The Keeper's Round", "par": 10, "glow": 3, "reach": 3,
     "names": ("sefa", "tam",),
     "map": ("#.#.fo.", "#.*..*.", "l...*.H", "##.*..#", "#.@#t*#", ".##*..#", ".*.xt##")},
    {"id": "c5w8", "name": "Home Before Dawn", "par": 9, "glow": 3, "reach": 3,
     "names": ("agathe", "corin",),
     "map": ("###*...", "l#.x..*", "*o.@.*.", "..*...H", "#.#f*t#", "#.#.###", "#t.*.*.")},
)
