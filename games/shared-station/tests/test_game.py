"""The engine through handle(): the station, suggestions, visits, waves, the save contract and the 14 achievements."""

import json

import pytest

import achievements
import card
import crews
import deeds
import game
import station


def call(**request):
    view = json.loads(game.handle(json.dumps(request)))
    assert "error" not in view, view
    return view


@pytest.fixture(autouse=True)
def fresh():
    game.game = game.Station()


def everything():
    return [{"game": d["game"], "data": {"achievements_earned": [d.get("achievement", "")] + ["x%d" % i for i in range(9)]}}
            for d in deeds.DEEDS]


def test_a_fresh_station_saves_as_nothing_and_shows_sixty_dark_rooms():
    view = call(action="open")
    assert game.get_state() == {} and len(view["rooms"]) == 60 and not any(r["lit"] for r in view["rooms"])
    assert len(view["goals"]) == 3 and view["hint"]["rung"] == 0 and not view["hint"]["hint"]


def test_a_scan_lights_rooms_counts_progress_and_they_stay_lit():
    view = call(action="scan", sources=[{"game": "grid", "data": {"achievements_earned": ["a", "b"]}},
                                        {"game": "hull-repair", "data": {"achievements_earned": ["ten_lit"]}}])
    assert [r["id"] for r in view["rooms"] if r["lit"]] == ["r34"] and view["goals"][0]["have"] == 2
    assert [f["id"] for f in view["fresh"]] == ["r34"] and "1 room lit up" in view["message"]
    view = call(action="scan", sources=[])
    assert view["rooms"][33]["lit"] and view["totals"]["lit"] == 1 and view["message"] == "The station is as you left it."
    view = call(action="select", room="r34")
    assert view["fresh"] == [] and view["rooms"][33]["plaque"] and view["ring"] == 3


def test_camera_and_stepping():
    view = call(action="ring", ring=2)
    assert view["selected"] == "r21" and view["camera"][2] < 600
    assert call(action="step", by=-1)["selected"] == "r30" and call(action="step", by=1)["selected"] == "r21"
    assert call(action="ring", ring=None)["camera"] == [0, 0, 600, 600]
    assert call(action="ring", ring=9)["ring"] is None


def test_the_ladder_opens_one_step_at_a_time_and_follows_the_difficulty():
    call(action="select", room="r34")
    rungs = [call(action="hint")["hint"] for _ in range(4)]
    assert [h["rung"] for h in rungs] == [1, 2, 3, 3]
    assert "Hull Repair" in rungs[0]["nudge"] and not rungs[0]["hint"] and "Patch Deck" in rungs[1]["hint"]
    assert rungs[2]["href"] == "../hull-repair/" and game.game.progress.opinion
    fresh_station = game.game = game.Station()
    call(action="difficulty", level="easy")
    assert call(action="hint")["hint"]["rung"] == 2
    call(action="difficulty", level="hard")
    call(action="select", room="r02")
    for _ in range(4):
        view = call(action="hint")
    assert view["hint"]["rung"] == 2 and not view["hint"]["answer"] and fresh_station.progress.opinion


def test_a_sample_crew_waves_back_so_no_friend_is_needed():
    view = call(action="visit_crew", crew="kettle")
    assert view["visit"]["lit"] == 22 and view["goals"] == [] and view["hint"] is None
    dark = next(r for r in view["rooms"] if not r["lit"])
    assert not dark["plaque"] and not dark["deed"] and "have" not in view["rooms"][0]
    view = call(action="wave", wave=4)
    assert view["totals"]["waves"] == 1 and view["shelf"][0]["name"] == "Amber Kettle"
    call(action="wave", wave=4)
    assert len(game.game.progress.shelf) == 1 and len(game.game.progress.sent) == 1
    assert call(action="leave")["visit"] is None
    for crew in crews.CREWS:
        assert 20 <= len(crew["lit"]) <= 45
        call(action="visit_crew", crew=crew["id"])
    assert game.game.progress.visits() == 3


def test_a_card_link_visits_and_its_wave_link_reaches_the_shelf():
    call(action="scan", sources=everything()[:12])
    call(action="name", adjective=3, noun=4)
    code = call(action="card", date="20261224")["card"]
    lit = set(game.game.progress.lit)
    game.game = game.Station()
    view = call(action="visit_card", code="https://example.test/games/shared-station/index.html#card=" + code.lower())
    assert view["visit"]["title"] == "Silver Comet's station" and {r["id"] for r in view["rooms"] if r["lit"]} == lit
    assert view["totals"]["lit"] == 0          # a visit never lights your own rooms
    reply = call(action="wave", wave=2)["visit"]["reply"]
    game.game = game.Station()
    view = call(action="receive", code=reply)
    assert view["shelf"] == [{"name": "Quiet Heron", "text": crews.WAVES[1]}]
    assert call(action="receive", code=reply)["message"] == "That wave is already on your shelf."
    assert call(action="receive", code="nonsense")["problem"] and call(action="visit_card", code=reply)["problem"]


def test_every_achievement_can_be_reached_alone():
    call(action="scan", sources=everything())
    assert len(game.game.progress.lit) == 60
    for room in deeds.ORDER:
        call(action="select", room=room)
    call(action="card", date="20261224")
    for crew in crews.CREWS:
        call(action="visit_crew", crew=crew["id"])
        call(action="wave", wave=1)
        call(action="leave")
    game.game.progress.lit.discard("r01")      # a dark room, so the ladder can be opened
    call(action="select", room="r01")
    for _ in range(3):
        call(action="hint")
    game.game.progress.lit.add("r01")
    view = call(action="open")
    assert [a["id"] for a in view["achievements"] if not a["earned"]] == []
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def test_the_save_round_trips_merges_and_refuses_rubbish():
    call(action="scan", sources=everything()[:20])
    call(action="visit_crew", crew="moth")
    call(action="wave", wave=9)
    state = json.loads(json.dumps(game.get_state()))
    game.game = game.Station()
    game.load_state(state)
    assert game.get_state() == state
    game.load_state({})                        # loading an older, emptier save takes nothing away
    assert game.get_state() == state
    game.game = game.Station()
    game.load_state({"lit": ["r01", "zz", 5], "shelf": [["x"], [[0, 0], 99], [[99, 0], 1]], "rungs": {"r01": 9, "q": 1},
                     "cards": ["<script>"], "name": [1.5, 2], "crews": "moth", "achievements_earned": ["whole_station"]})
    assert game.get_state() == {"lit": ["r01"], "achievements_earned": ["first_light"]}
    for bad in (None, 3, "x", []):
        game.load_state(bad)
    assert call(action="reset")["totals"]["lit"] == 0 and game.get_state() == {}


def test_unknown_requests_are_refused_and_bad_values_ignored():
    assert json.loads(game.handle('{"action": "fly"}'))["error"]
    assert json.loads(game.handle("not json"))["error"]
    for request in ({"action": "select", "room": "r99"}, {"action": "wave", "wave": 1}, {"action": "step", "by": 5},
                    {"action": "visit_crew", "crew": 4}, {"action": "difficulty", "level": "x"}, {"action": "card", "date": "soon"},
                    {"action": "name", "adjective": -1, "noun": 0}, {"action": "scan", "sources": "no"}):
        call(**request)
    assert game.get_state() == {}
    assert station.percent(set()) == 0 and card.WAVE_COUNT == len(crews.WAVES) == 12
