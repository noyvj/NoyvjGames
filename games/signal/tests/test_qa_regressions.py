"""QA-2: engine bugs found by playing Signal through reloads and hand-edited saves."""
import json


def _reload(g):
    """What the page does on a reload: a fresh engine takes the stored state, then boots."""
    data = json.loads(json.dumps(g.m.get_state()))
    g.m.reset_engine()
    assert g.m.load_state(data) is True
    return g.call("boot")["view"]


def test_a_reload_resumes_the_practice_puzzle_that_was_open(g):
    g.call("boot")
    code = g.call("practice", mode="easy")["view"]["session"]["code"]
    g.call("ping", r=3, c=3)
    view = _reload(g)
    assert view["session"]["type"] == "practice" and view["session"]["code"] == code
    assert len(view["pings"]) == 1


def test_a_reload_resumes_the_archive_day_that_was_open(g):
    g.set_day(5)
    g.call("boot")
    past = g.set_day(2)
    g.set_day(5)
    g.call("open", date=past, mode="hard")
    view = _reload(g)
    assert (view["session"]["type"], view["session"]["date"], view["session"]["mode"]) == ("archive", past, "hard")


def test_markers_placed_before_the_first_ping_survive_a_reload(g):
    g.call("boot")
    assert g.call("mark", r=3, c=3)["ok"]
    assert _reload(g)["marks"] == [[3, 3]]


def test_yesterdays_unpinged_markers_do_not_move_to_today(g):
    g.call("boot")
    g.call("mark", r=3, c=3)
    data = json.loads(json.dumps(g.m.get_state()))
    g.set_day(1)
    g.m.reset_engine()
    g.m.load_state(data)
    assert g.call("boot")["view"]["marks"] == []


def test_a_save_loaded_during_play_never_moves_the_player(g):
    g.call("boot")
    g.call("practice", mode="easy")
    other = json.loads(json.dumps(g.m.get_state()))
    g.call("open", date=g.set_day(0), mode="hard")
    g.m.load_state(other)
    assert g.call("boot")["view"]["session"]["mode"] == "hard"


def test_a_damaged_saved_session_is_ignored(g):
    g.call("boot")
    base = json.loads(json.dumps(g.m.get_state()))
    for bad in (None, 5, {"type": [], "mode": "easy"}, {"type": "archive", "mode": {}}, {"type": "daily", "mode": "easy", "date": 9},
                {"type": "daily", "mode": "easy", "date": None, "marks": [[99, 99]]}):
        g.m.reset_engine()
        assert g.m.load_state(dict(base, session=bad)) is True
        assert g.call("boot")["view"]["marks"] == []


def test_huge_hand_edited_counts_are_dropped_so_the_state_can_still_be_written(g):
    g.call("boot")
    huge = 10 ** 40
    g.m.load_state({"practice_stats": {"easy": {"played": huge, "won": huge, "pings_hist": [huge] * 8}}})
    stats = g.m.get_state()["practice_stats"]["easy"]
    assert stats == {"played": 0, "won": 0, "pings_hist": [0] * 8}
