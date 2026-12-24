"""QI-53: the opt-in Ironman mode (shared/ironman.js holds the switch; the engine holds the rule and the badges)."""

import json

import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def fresh(iron=False):
    game.game.__init__()
    call(action="ironman", on=iron)
    return call(action="open")


def teardown_function():
    game.ironman = False


def test_off_is_the_default_and_nothing_about_a_normal_game_is_saved():
    v = fresh()
    assert v["ironman"] == {"on": False, "locked": False, "attempt": False, "can_change": True, "badge": False, "count": 0, "of": 60}
    call(action="treat", p=0, x=0)
    assert "iron" not in game.get_state() and "iron_run" not in game.get_state()
    assert call(action="restore")["ok"]


def test_a_clean_finish_of_an_ironman_run_earns_the_badge_and_keeps_it():
    fresh(True)
    v = call(action="treat", p=0, x=0)
    assert v["result"]["iron"] == "earned" and v["ironman"]["badge"] and v["ironman"]["count"] == 1
    assert game.get_state()["iron"] == ["1-1"]
    assert call(action="restore")["ok"] is False and call(action="undo")["ok"] is False
    call(action="ironman", on=False)
    assert call(action="restore")["ok"]                     # the run is over: switching off allows a replay
    assert call(action="open")["ironman"]["badge"]


def test_a_rough_ironman_finish_gets_no_badge():
    fresh(True)
    v = call(action="comfort", p=0)
    assert v["result"]["iron"] == "missed" and not v["ironman"]["badge"] and "Restore" not in v["result"]["line"]
    assert "iron" not in game.get_state()


def test_a_live_run_stays_held_after_the_switch_goes_off_and_after_a_reload():
    fresh()
    call(action="pick", shift="1-2")
    call(action="ironman", on=True)
    v = call(action="borrow", item=0)
    assert v["ironman"]["attempt"] and v["ironman"]["locked"] and not v["ironman"]["can_change"]
    saved = game.get_state()
    assert saved["iron_run"] == ["1-2"]
    call(action="ironman", on=False)
    for action in ("undo", "restore"):
        v = call(action=action)
        assert not v["ok"] and v["message"] == game.IRON_REFUSAL
    call(action="pick", shift="1-1")
    assert call(action="open")["ironman"]["can_change"]
    game.game.__init__()
    game.load_state(saved)
    assert call(action="open")["ironman"]["locked"] and call(action="restore")["ok"] is False


def test_the_answer_rung_never_acts_or_restores_on_a_held_run(monkeypatch):
    fresh(True)
    call(action="borrow", item=0)
    monkeypatch.setattr(game.hints, "next_action", lambda *args: None)     # as when a clean finish is gone
    for _ in range(3):
        v = call(action="hint")
    assert v["hint"]["kind"] == "locked" and "Restore" not in v["hint"]["answer"]
    assert call(action="hint_do")["ok"] is False


def test_bad_saved_values_fall_back_and_old_saves_load():
    fresh()
    game.load_state({"iron": ["1-1", "nope", 3], "iron_run": "1-1"})
    assert game.game.iron == [] and game.game.attempts == set()      # a badge needs a Clean seal under it
    game.load_state({"best": {"1-1": 3}})
    assert call(action="open")["ironman"]["count"] == 0


def test_a_run_at_the_length_limit_is_never_held():
    fresh(True)
    call(action="borrow", item=0)
    game.game.tokens = game.game.tokens * game.MAX_TOKENS
    assert game.game.locked() is False
    assert call(action="restore")["ok"]
