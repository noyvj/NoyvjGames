import json

from helpers import fresh, send

import game


def test_chart_to_fight():
    view = fresh()
    assert view["phase"] == "map" and view["map"]["medals_total"] == 36 and view["map"]["next"] == "s01"
    assert len([s for r in view["map"]["regions"] for s in r["sectors"]]) == 12
    view = send("start", sector="s01")
    assert view["phase"] == "refit" and view["run"]["enemy"]["name"] == "Drone Picket"
    assert len(view["run"]["intents"]) == 3 and view["run"]["intents"][0]["text"] == "Attack 6"
    view = send("engage")
    assert view["phase"] == "fight" and view["run"]["forecast"]["plain"]["dealt"] == 5
    assert view["run"]["forecast"]["over"]["dealt"] == 10
    said = view["run"]["forecast"]["over"]
    view = send("fire", overclock=True)
    assert view["run"]["enemy"]["hp"] == view["run"]["enemy"]["hp_max"] - said["dealt"]
    assert view["run"]["heat"] == said["heat"] and "Laser fires twice." in view["run"]["log"]


def test_easy_shows_five_intents():
    fresh("easy")
    assert len(send("start", sector="s01")["run"]["intents"]) == 5
    send("difficulty", level="normal")


def test_swaps_and_reset():
    fresh()
    send("start", sector="s01")
    send("engage")
    send("swap", slot=0)
    view = send("swap", slot=1)
    assert view["run"]["swaps_left"] == 0
    assert "No swaps" in send("swap", slot=2)["message"]
    assert send("reset_turn")["run"]["swaps_left"] == 2


def test_retry_and_leave_lose_nothing():
    fresh()
    send("start", sector="s01")
    send("move", a=0, b=5)
    send("engage")
    view = send("retry")
    assert view["phase"] == "refit" and view["stats"]["retries"] == 1
    view = send("leave")
    assert view["phase"] == "map" and view["hangar"]["ring"][0] == "repair", "the arrangement is remembered"


def test_ship_choice_and_bad_requests():
    fresh()
    assert "do not have" in send("ship", ship="heron")["message"]
    send("start", sector="s01")
    assert "Leave the run" in send("ship", ship="wren")["message"]
    for request in ({"action": "start", "sector": "zz"}, {"action": "swap", "slot": True}, {"action": "move", "a": -1, "b": 2},
                    {"action": "set", "slot": 0, "module": "zap"}, {"action": "nothing"}, {"action": "difficulty", "level": 3}):
        assert "phase" in json.loads(game.handle(json.dumps(request)))
    assert json.loads(game.handle("not json"))["error"] == "bad request"
    assert json.loads(game.handle("[]"))["error"] == "bad request"


def test_after_a_win_the_refit_shows_the_next_enemy():
    fresh()
    send("start", sector="s01")
    view = send("engage")
    game.GAME.run.fight.enemy_hp = 1
    view = send("fire")
    assert view["phase"] == "refit" and view["run"]["fight_no"] == 2
    assert view["run"]["enemy"]["hp"] == view["run"]["enemy"]["hp_max"] == 28
    send("move", a=0, b=1)
    assert [s["id"] for s in send("open")["run"]["slots"]] == send("open")["hangar"]["ring"]
