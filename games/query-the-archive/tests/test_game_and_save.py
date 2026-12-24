"""The engine's requests, the records that are saved, and loading a save: every field checked, nothing ever run."""

import json

import check
import game
import record
import slips
from helpers import call, file, new_game


def test_a_fresh_game_saves_as_nothing():
    new_game()
    assert game.get_state() == {}


def test_filing_marks_clean_unaided_and_tidy():
    new_game()
    view = file("c1s1")
    assert view["verdict"]["title"] == "Stamped and filed" and view["slip"]["filed"] and view["slip"]["note"]
    state = game.get_state()
    assert state["filed"] == {"c1s1": "SELECT name FROM crew"}
    assert state["clean"] == state["unaided"] == state["tidy"] == ["c1s1"] and state["searches"] == 1


def test_a_wrong_search_costs_nothing_and_a_fresh_page_gives_another_first_try():
    new_game()
    call("slip", id="c1s1")
    view = call("search", text="SELECT role FROM crew")
    assert view["verdict"]["kind"] == "wrong" and "Nothing is lost" in view["verdict"]["text"] and view["result"]["total"] == 40
    call("search", text="SELECT nmae FROM crew")                 # not a table, so it is not counted against the first try
    file("c1s1")
    assert game.game.record["clean"] == []
    view = call("fresh")
    assert view["editor"] == "" and view["result"] is None and view["slip"]["filed"]
    call("search", text="SELECT name FROM crew")
    assert game.game.record["clean"] == ["c1s1"] and "c1s1" in game.game.record["filed"]
    assert not (new_game() and call("fresh")["ok"])


def test_a_longer_answer_passes_but_is_not_tidy():
    new_game()
    file("c2s1", "SELECT name FROM crew WHERE deck = 3 AND deck = 3")
    assert "c2s1" in game.game.record["filed"] and game.game.record["tidy"] == []
    call("search", text="SELECT name FROM crew WHERE deck = 3;")
    assert game.game.record["tidy"] == ["c2s1"]


def test_a_refused_write_is_remembered_once_and_changes_nothing():
    new_game()
    view = call("search", text="DELETE FROM crew")
    assert view["verdict"]["kind"] == "error" and "does not forget" in view["verdict"]["title"]
    assert game.get_state()["refused"] is True and "refused" in game.get_state()["achievements_earned"]
    assert call("search", text="SELECT COUNT(*) FROM crew")["result"]["rows"] == [[40]]


def test_drafts_are_kept_per_slip_and_next_skips_filed_ones():
    new_game()
    call("draft", text="SELECT na")
    assert call("slip", id="c1s2")["editor"] == ""
    assert call("slip", id="c1s1")["editor"] == "SELECT na"
    file("c1s2")
    call("slip", id="c1s1")
    assert call("next")["current"] == "c1s3"
    assert not call("slip", id="zz")["ok"] and call("open")["current"] == "c1s3"


def test_a_save_round_trips_through_json_and_runs_nothing(monkeypatch):
    new_game()
    file("c1s1")
    call("hint")
    call("slip", id="c2s2")
    call("draft", text="DELETE FROM crew")
    state = json.loads(json.dumps(game.get_state()))
    new_game()
    monkeypatch.setattr(check, "judge", lambda *a: (_ for _ in ()).throw(AssertionError("a load ran a query")))
    game.load_state(state)
    assert game.get_state() == state
    view = call("open")
    assert view["result"] is None and view["verdict"] is None and view["editor"] == "DELETE FROM crew"


def test_loading_checks_every_field():
    bad = {"current": "nope", "filed": {"c1s1": 5, "zz": "SELECT 1", "c1s2": "x" * 5000, "c1s3": "SELECT * FROM parts"},
           "clean": ["c1s3", "c1s1", 7, "c1s3"], "unaided": "c1s3", "miss": {"c1s1": -2, "c1s3": True}, "helped": {"c1s1": 9},
           "rungs": [1], "drafts": {"desk": "SELECT 1", "q": "x"}, "clauses": ["SELECT", "BOGUS", 3], "tables": ["crew", "secrets"],
           "searches": "many", "refused": "yes", "achievements_earned": ["first_slip"]}
    loaded = record.from_dict(bad)
    assert loaded["current"] == slips.IDS[0] and loaded["filed"] == {"c1s3": "SELECT * FROM parts"}
    assert loaded["clean"] == ["c1s3"] and loaded["unaided"] == [] and loaded["miss"] == {} and loaded["helped"] == {} and loaded["rungs"] == {}
    assert loaded["drafts"] == {"desk": "SELECT 1"} and loaded["clauses"] == ["SELECT"] and loaded["tables"] == ["crew"]
    assert loaded["searches"] == 0 and loaded["refused"] is False
    for junk in (None, [], "x", 5):
        assert record.from_dict(junk) == record.fresh()


def test_bad_requests_never_crash():
    new_game()
    for request in ({"action": "search"}, {"action": "search", "text": 5}, {"action": "draft"}, {"action": "slip", "id": []},
                    {"action": "search", "text": "x" * 9000}, {"action": "draft", "text": None}):
        assert "error" not in json.loads(game.handle(json.dumps(request))), request
    assert json.loads(game.handle("{"))["error"] and json.loads(game.handle('{"action":"dance"}'))["error"]
    assert json.loads(game.handle("[]"))["error"]
