"""The requests the page sends: moving, glitches, the log, leaving, decoys, Free Poke, hints, replay and difficulty."""

import json

import game
import hints
import rooms
from helpers import find_all, fresh, h, leave, walk


def test_a_fresh_game_shows_room_one_and_saves_nothing():
    view = fresh()
    assert view["room"]["id"] == "r01" and view["stats"] == {"rooms": "0/36", "found": "0/56", "quirks": "0/6", "decoys": "0/3"}
    assert game.get_state() == {}
    assert "<svg" in view["room"]["svg"] and "You are at" in view["room"]["describe"]


def test_a_glitch_is_stamped_and_logged_once():
    fresh()
    entry = rooms.BY_ID["r01"].data["glitches"][0]
    view = walk("r01", entry["route"])
    assert view["stamp"][0]["new"] and view["stamp"][0]["event"] == "key_spare" and "GLITCH" in view["message"]
    assert view["stats"]["found"] == "1/56" and view["stats"]["quirks"] == "1/6"
    assert [r for r in view["room"]["rules"] if r["event"] == "key_spare"][0]["broken"]
    again = walk("r01", entry["route"])
    assert not again["stamp"][0]["new"] and again["stats"]["found"] == "1/56"


def test_refused_moves_change_nothing_and_say_why():
    fresh()
    before = h("open")["room"]
    out = h("move", dir="U")
    assert not out["ok"] and out["room"]["moves"] == 0 and out["room"]["you"] == before["you"]
    assert not h("move", dir="x")["ok"] and not h("room", id="zz")["ok"] and not h("poke", on="yes")["ok"]
    assert "error" in json.loads(game.handle("not json")) and "error" in json.loads(game.handle('{"action": "nope"}'))


def test_leaving_cleanly_ends_the_attempt_and_reset_brings_you_back():
    fresh()
    out = leave("r01")
    assert out["room"]["ended"] and out["room"]["clean"] and out["stats"]["rooms"] == "1/36"
    assert not h("move", dir="U")["ok"]
    out = h("reset")
    assert not out["room"]["ended"] and out["room"]["moves"] == 0
    assert game.game.state.resets == 0, "a reset with no glitch in the attempt is not counted"


def test_only_an_honest_room_can_be_signed_off():
    fresh()
    assert not h("signoff")["ok"]
    out = leave("r01")
    assert out["room"]["can_signoff"]
    out = h("signoff")
    assert "disagrees" in out["message"] and out["stats"]["decoys"] == "0/3"
    out = leave("r09")
    assert out["room"]["can_signoff"]
    out = h("signoff")
    assert out["stats"]["decoys"] == "1/3" and out["room"]["signed_off"] and not out["room"]["can_signoff"]
    assert not h("signoff")["ok"]
    assert h("log")["log"]["checked"] == [{"number": 9, "name": "Quiet Depot"}]


def test_a_room_with_a_logged_glitch_offers_no_sign_off():
    fresh()
    find_all("r01")
    assert not leave("r01")["room"]["can_signoff"]


def test_free_poke_keeps_the_room_going_past_the_exit():
    fresh()
    h("poke", on=True)
    out = leave("r01")
    assert not out["room"]["ended"] and h("move", dir="U")["ok"] is not None
    entry = rooms.BY_ID["r04"].data["glitches"][0]
    walk("r04", entry["route"])
    assert game.game.state.poke_found
    assert not h("poke", on=False)["poke"]


def test_hints_go_nudge_squares_answer_and_play_counts_as_a_find():
    fresh()
    h("room", id="r04")
    assert not h("play")["ok"]
    out = h("hint")
    assert out["hints"]["rungs"] == 1 and "Walls are solid" in out["hints"]["lines"][0]
    out = h("hint")
    assert "squares 1 and 2" in out["hints"]["lines"][1] and out["room"]["svg"].count('class="gh-hint"') == 2
    assert not out["hints"]["can_play"]
    out = h("hint")
    assert out["hints"]["can_play"] and not out["hints"]["more"] and not h("hint")["ok"]
    out = h("play")
    assert out["stats"]["found"] == "1/56" and len(out["frames"]) == len(rooms.BY_ID["r04"].data["glitches"][0]["route"]) + 1
    assert not h("hint")["ok"], "everything in the room is logged"


def test_every_glitch_has_two_hint_squares_inside_its_room():
    for room in rooms.ALL:
        for entry in room.data["glitches"]:
            first, last = hints.squares(room, entry)
            assert 0 <= first < room.width * room.height and 0 <= last < room.width * room.height and first != last, (room.id, entry["id"])


def test_an_honest_room_answers_hints_without_inventing_a_fault():
    fresh()
    h("room", id="r09")
    for _ in range(3):
        out = h("hint")
    assert "no glitch" in out["hints"]["lines"][2] and not out["hints"]["can_play"]


def test_difficulty_only_changes_the_help():
    fresh("easy")
    out = h("room", id="r01")
    assert [r["event"] for r in out["room"]["rules"] if r["thin"]] == ["key_spare"]
    page = h("log")["log"]["chapters"][0]["pages"][0]
    assert page["number"]
    h("difficulty", level="hard")
    page = h("log")["log"]["chapters"][0]["pages"][0]
    assert page["rule"] == "Not yet." and "number" not in page
    h("hint")
    h("hint")
    assert not h("hint")["ok"] and not h("play")["ok"]
    assert not h("difficulty", level="silly")["ok"]
    h("difficulty", level="normal")


def test_the_log_has_56_pages_and_replays_your_own_moves():
    fresh()
    assert not h("replay", room="r01", event="key_spare")["ok"]
    long_way = "UD"                                   # nothing: walls above
    entry = rooms.BY_ID["r01"].data["glitches"][0]
    walk("r01", "DU" + entry["route"])
    log = h("log")["log"]
    pages = [p for c in log["chapters"] for p in c["pages"]]
    assert len(pages) == 56 and sum(p["found"] for p in pages) == 1 and long_way
    page = [p for p in pages if p["found"]][0]
    assert page["count"] == len(entry["route"]) + 2 and page["par"] == len(entry["route"])
    frames = h("replay", room="r01", event="key_spare")["frames"]
    assert len(frames) == page["count"] + 1 and "GLITCH" in frames[-1]["text"]
    walk("r01", entry["route"])                       # a shorter way replaces the longer one
    assert len(game.game.state.found["r01"]["key_spare"]) == len(entry["route"])


def test_every_listed_glitch_is_on_its_rooms_rule_card():
    fresh()
    for room in rooms.ALL:
        card = {r["event"] for r in h("room", id=room.id)["room"]["rules"]}
        assert {g["id"] for g in room.data["glitches"]} <= card, room.id


def test_every_glitch_and_every_way_out_can_be_played_through_the_page_requests():
    fresh()
    for room in rooms.ALL:
        find_all(room.id)
        assert leave(room.id)["room"]["clean"], room.id
    out = h("open")
    assert out["stats"] == {"rooms": "36/36", "found": "56/56", "quirks": "6/6", "decoys": "0/3"}
    assert all(w["known"] for w in out["wall"])


def test_no_promise_of_silence():
    info = " ".join(h("open")["info"]["pledge"]).lower()
    assert "no sound unless you switch it on" in info
