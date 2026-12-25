"""R4-PU-4: every solve finds a lost probe; five clear a sector and open the next."""
import json


def distress(g):
    return g.call("collection")["collection"]["distress"]


def practise_wins(g, count):
    for preset in ("easy",):
        g.m.S["practice_stats"][preset].update(played=count, won=count)


def test_a_new_player_has_one_open_sector_and_no_names(g):
    g.call("boot")
    data = distress(g)
    assert data["found"] == 0 and data["total"] == 40 and data["latest"] is None
    assert [s["open"] for s in data["sectors"]] == [True] + [False] * 7
    assert data["sectors"][1]["probes"] == []
    assert "Wren" not in json.dumps(data["sectors"][0]["probes"])


def test_a_win_finds_the_first_probe_and_a_loss_finds_nothing(g):
    g.call("boot")
    g.lose_current()
    assert distress(g)["found"] == 0
    g.call("open", date=g.set_day(0), mode="hard")
    g.win_current()
    data = distress(g)
    assert data["found"] == 1 and data["latest"] == {"name": "Wren", "sector": "Harbour Shallows"}


def test_five_solves_clear_a_sector_and_open_the_next(g):
    g.call("boot")
    practise_wins(g, 5)
    data = distress(g)
    assert data["sectors"][0]["found"] == 5 and data["sectors"][1]["open"] and data["sectors"][1]["found"] == 0
    assert not data["sectors"][2]["open"]


def test_the_map_stops_at_forty(g):
    g.call("boot")
    practise_wins(g, 500)
    data = distress(g)
    assert data["found"] == 40 and all(s["found"] == 5 for s in data["sectors"])
    assert data["latest"]["name"] == "Homecoming"
