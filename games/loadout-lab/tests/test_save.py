"""The save contract: what is written comes back, and nothing in a save is trusted."""

import json

import challenges
import game
import hints
from helpers import fit, fresh, h, pass_challenge, run


def round_trip():
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    return state


def test_progress_round_trips():
    fresh()
    pass_challenge("c1w1")
    run("c1w2", challenges.BY_ID["c1w2"]["broken"])
    h("challenge", id="c1w3")
    fit("1---")
    h("hint")
    h("clue")
    state = round_trip()
    assert state["schema"] == 1 and state["current"] == "c1w3" and state["bench"]["c1w3"] == "1---"
    assert state["found"] == {"c1w1": [hints.answer(challenges.BY_ID["c1w1"])]} and state["broken"] == ["c1w2"]
    assert state["rungs"] == {"c1w3": 1} and state["clues"] == ["c1w3"] and state["tally"]["runs"] == 2
    assert "first_pass" in state["achievements_earned"] and "first_broken" in state["achievements_earned"]


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}


def test_loading_keeps_the_difficulty_of_this_browser():
    fresh("easy")
    pass_challenge("c1w1")
    state = game.get_state()
    h("difficulty", level="hard")
    game.load_state(state)
    assert game.game.difficulty == "hard" and "difficulty" not in state
    h("difficulty", level="normal")


def test_nothing_in_a_save_is_trusted():
    fresh()
    good = hints.answer(challenges.BY_ID["c1w1"])
    bad = {"current": "c5w8", "found": {"c1w1": ["0000", good, good, "9999", 7, "----"], "c1w2": "0000", "zz": [good]},
           "bench": {"c1w1": "9999", "c1w2": "----", "zz": "0000"}, "broken": ["c1w4", "zz", 3], "used": ["ember", "hammer", []],
           "rungs": {"c1w1": 9, "zz": 1}, "clues": "c1w1", "tally": {"runs": -5, "swaps": "3", "pairs": 2},
           "achievements_earned": ["all_broken"]}
    game.load_state(bad)
    state = game.get_state()
    assert state["found"] == {"c1w1": [good]} and state["broken"] == ["c1w4"] and state["used"] == ["ember"]
    assert state["tally"] == {"runs": 0, "swaps": 0, "pairs": 2}
    assert "bench" not in state and "rungs" not in state and "current" not in state and "all_broken" not in state["achievements_earned"]
    for junk in (None, [], "x", 3, {"found": [], "bench": 5, "broken": {}, "tally": []}):
        game.load_state(junk)
        assert game.get_state() == {}


def test_a_full_catalogue_stays_a_small_save():
    fresh()
    import calc
    game.load_state({"found": {cid: calc.passing(d["rig"], d["req"]) for cid, d in challenges.BY_ID.items()}, "broken": list(challenges.ORDER)})
    state = game.get_state()
    assert len(json.dumps(state)) < 20_000 and sum(len(v) for v in state["found"].values()) == challenges.PASS_TOTAL
    round_trip()
