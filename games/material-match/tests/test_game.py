"""The entry point: what the page can ask for, what is saved and what a damaged save does."""

import json

import pytest

import briefs
import game
import materials
import shelf


@pytest.fixture(autouse=True)
def fresh():
    game.game.__init__()
    yield
    game.game.__init__()


def send(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def solve(bid):
    send("brief", id=bid)
    for pid, mid in briefs.BY_ID[bid]["answer"].items():
        send("put", part=pid, material=mid)
    return send("check")


def test_open_sends_the_catalogue_once():
    first = send("open")
    assert set(first["catalog"]["materials"]) == set(materials.IDS)
    assert "catalog" not in send("brief", id="t2")


def test_a_fresh_game_saves_as_nothing():
    send("open")
    assert game.get_state() == {}


def test_a_miss_costs_nothing_and_a_hit_is_counted():
    send("put", material="aluminium")
    out = send("check")
    assert not out["verdict"]["cleared"] and out["totals"]["cleared"] == 0 and out["totals"]["known"] == 0
    send("put", material="steel")
    out = send("check")
    assert out["totals"] == dict(out["totals"], cleared=1, parts=1, known=1)
    assert out["brief"]["tries"] == 2 and game.game.first == []


def test_coming_back_to_a_brief_gives_another_first_check():
    send("put", material="aluminium")
    send("check")
    assert solve("t1")["totals"]["cleared"] == 1
    assert game.game.first == ["t1"]
    solve("t1")
    assert game.game.first == ["t1"]


def test_a_cleared_brief_stays_cleared_when_picks_change():
    solve("t1")
    send("put", material="aluminium")
    assert not send("check")["verdict"]["cleared"]
    out = send("open")
    assert out["totals"]["cleared"] == 1 and out["brief"]["made"] == [materials.name(briefs.BY_ID["t1"]["answer"]["head"])]


def test_checking_needs_every_part():
    send("brief", id="t8")
    assert not send("check")["ok"]
    assert game.game.tries == {}


def test_save_round_trip():
    for brief in briefs.ALL:
        solve(brief["id"])
    send("brief", id="t3")
    send("put", material="cork")
    send("sort", by="density", descending=True)
    send("filter", family="metal", prop="density", op="max", limit=5000)
    saved = json.loads(json.dumps(game.get_state()))
    before = send("open")
    game.game.__init__()
    game.load_state(saved)
    assert json.loads(json.dumps(game.get_state())) == saved
    after = send("open")
    for key in ("totals", "brief", "floor", "shelf", "sort", "filter"):
        assert after[key] == before[key], key


@pytest.mark.parametrize("bad", [None, 5, "x", [], {"cleared": "t1"}, {"cleared": ["zz", 3, None]}, {"cleared": ["t1"]},
                                 {"cleared": ["t1"], "best": {"t1": {"head": "cork"}}}, {"brief": [], "picks": {"t1": 4}},
                                 {"tries": {"t1": -1, "t2": True, "t3": "3"}}, {"sort": ["price", 1]}, {"filter": {"limit": "9", "prop": "density"}},
                                 {"known": [{}]}, {"best": []}])
def test_damaged_saves_load_as_far_as_they_can(bad):
    game.load_state(bad)
    out = send("open")
    assert out["totals"]["cleared"] == 0
    assert game.game.tries == {}


def test_saved_wins_are_judged_again():
    game.load_state({"cleared": ["t1", "t2"], "best": {"t1": {"head": "steel"}, "t2": {"bar": "cork"}}})
    assert game.game.cleared == ["t1"] and game.game.known == ["steel"]


def test_sorting_puts_unlisted_figures_last_either_way():
    for descending in (False, True):
        order = shelf.ordered("crush", descending, shelf.NO_FILTER)
        listed = [m for m in order if materials.value(m, "crush")]
        assert order[:len(listed)] == listed and len(order) == materials.TOTAL


def test_filters_only_hide():
    out = send("filter", family="metal", prop="density", op="max", limit=5000)
    assert {c["id"] for c in out["shelf"]} == {"aluminium", "titanium", "magnesium"}
    assert out["hidden"] == materials.TOTAL - 3
    assert send("clearfilter")["hidden"] == 0


@pytest.mark.parametrize("request_", ["", "[]", "null", '{"action": 1}', '{"action": "nope"}'])
def test_bad_requests_are_refused(request_):
    assert "error" in json.loads(game.handle(request_))


def test_odd_fields_never_crash():
    for action in ("brief", "part", "put", "take", "sort", "filter", "check"):
        out = send(action, id=[], material={}, part=7, by=None, limit="x", prop=[])
        assert "brief" in out
