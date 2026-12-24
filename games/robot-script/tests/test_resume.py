"""R4-RSMO-5: a short visit reopens the same room with the unfinished list and the gap being written at."""

import json

import game


def _ask(**request):
    return json.loads(game.handle(json.dumps(request)))


def _reload():
    saved = json.loads(json.dumps(game.get_state()))
    game.game.__init__()
    game.load_state(saved)
    return saved


def setup_function(_):
    game.game.__init__()


def test_the_room_list_and_gap_come_back():
    _ask(action="pick", room="long-hall")
    _ask(action="insert", kind="F")
    _ask(action="insert", kind="F")
    _ask(action="cursor", list="main", index=1)
    saved = _reload()
    assert saved["at"] == ["main", 1]
    view = _ask(action="open")
    assert view["room"]["id"] == "long-hall" and view["program"]["size"] == 2
    assert view["program"]["cursor"] == {"list": "main", "index": 1}


def test_a_gap_at_the_end_is_not_written_and_old_saves_load_as_before():
    _ask(action="insert", kind="F")
    assert "at" not in game.get_state()
    game.load_state({"draft": {"wake-up": "main: F F"}})
    assert _ask(action="open")["program"]["cursor"] == {"list": "main", "index": 2}


def test_a_nonsense_gap_is_ignored():
    for at in (None, "main", ["main", 9], ["zz", 0], ["main", True], ["main"], [3, 1]):
        game.load_state({"draft": {"wake-up": "main: F F"}, "at": at})
        assert _ask(action="open")["program"]["cursor"] == {"list": "main", "index": 2}
