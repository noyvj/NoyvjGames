"""R4-PX-18: every path panel has exactly one path."""
import json

import game
import room_paths as P


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def solutions(panel, limit=2):
    _rows, start, end, _dots = P.PANELS[panel]
    cells, width = P.cells_of(panel)
    found = []

    def readable_so_far(atoms):
        return any(P.reads(atoms + tail) for tail in ([], ["o"], ["3"], ["k", "o"]))

    def walk(path):
        if len(found) >= limit:
            return
        if path[-1] == end:
            if not P.check(panel, path):
                found.append(list(path))
            return
        here = path[-1]
        for step in range(len(cells)):
            if step not in path and cells[step] != "." and P.adjacent(here, step, width) \
                    and readable_so_far([cells[i] for i in path + [step]]):
                walk(path + [step])

    walk([start])
    return found


def test_every_panel_has_exactly_one_path():
    assert len(P.PANELS) == 10
    for panel in range(len(P.PANELS)):
        assert len({len(r) for r in P.PANELS[panel][0]}) == 1
        assert len(solutions(panel)) == 1, panel


def test_drawing_it_finishes_the_panel_and_a_bad_path_says_why():
    game.state.contact["bridge"] = True
    path = solutions(0)[0]
    bad = call(action="room", room="paths", op="draw", panel=0, path=path[:-1])
    assert not bad["result"]["ok"] and "rooms" not in game.get_state()
    good = call(action="room", room="paths", op="draw", panel=0, path=path)
    assert good["result"]["ok"] and good["room"]["panels"][0]["done"]
    for junk in ({"panel": 99, "path": []}, {"panel": 0, "path": "0,1"}, {"panel": 0, "path": [True]}):
        assert call(action="room", room="paths", op="draw", **junk)["result"] is None


def test_labels_name_shapes_never_meanings():
    game.state.contact["bridge"] = True
    text = json.dumps(call(action="room", room="paths")["room"]["panels"])
    for word in ("water", "grain", "fire", "big", "small thing", "plural", "negate", "ask"):
        assert word not in text
