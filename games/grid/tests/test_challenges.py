"""GC-27 opt-in challenges: pick one before the first build, judged after 20 rounds (Net-Zero Sprint can end early),
nothing lost when missed, the badge and best banked in the career, saves and the page wiring. Every challenge is
winnable by planning (no luck): the bots below win them."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text

QUIET = dict(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)


def _run(state, build_order, rounds=20, per_round_cap=None):
    """Each round: build from build_order (first affordable) until capacity covers demand, then advance."""
    for _ in range(rounds):
        spent = 0
        for _ in range(12):
            if state.total_capacity() >= state.demand + 10:
                break
            for plant in build_order:
                cost = state.plant_cost(plant)
                if per_round_cap is not None and spent + cost > per_round_cap:
                    continue
                if state.build_plant(plant):
                    spent += cost
                    break
            else:
                break
        state.advance_round(**QUIET)


def test_a_fresh_run_has_no_challenge_and_old_saves_load(game_env):
    m = game_env.module
    assert game_env.state.challenge == "" and game_env.state.challenge_result == ""
    data = m.get_state()
    assert "challenge" not in data and "challenge_result" not in data
    m.load_state(data)
    assert game_env.state.challenge == ""


def test_choosing_is_only_possible_before_the_first_build(game_env):
    s = game_env.state
    assert s.set_challenge("frugal") is True and s.challenge == "frugal"
    assert s.set_challenge("not-a-challenge") is False and s.challenge == "frugal"
    assert s.set_challenge("") is True and s.challenge == ""
    game_env.build("coal")
    assert s.set_challenge("frugal") is False and s.challenge == ""


def test_net_zero_sprint_can_be_won_early_with_renewables(game_env):
    s = game_env.state
    s.set_challenge("net_zero_sprint")
    s.funds = 2000
    _run(s, ["hydro", "wind", "solar"], rounds=6)
    assert s.challenge_result == "won"
    assert 1 <= s.challenge_rounds <= 6
    assert "Net-Zero Sprint met" in s.challenge_message


def test_net_zero_sprint_with_only_nuclear_is_missed_but_nothing_is_lost(game_env):
    s = game_env.state
    s.set_challenge("net_zero_sprint")
    _run(s, ["nuclear"], rounds=20)
    assert s.challenge_result == "missed"
    assert s.round_number == 21 and s.funds > 0
    s.advance_round(**QUIET)  # the run goes on as a normal run
    assert s.round_number == 22


def test_coal_forever_is_won_with_two_coal_and_a_clean_rest(game_env):
    s = game_env.state
    s.set_challenge("coal_forever")
    s.build_plant("coal")
    s.build_plant("coal")
    _run(s, ["nuclear"], rounds=20)
    assert s.plant_counts["coal"] == 2
    assert s.challenge_result == "won", s.challenge_message


def test_coal_forever_is_missed_without_the_coal(game_env):
    s = game_env.state
    s.set_challenge("coal_forever")
    _run(s, ["nuclear"], rounds=20)
    assert s.challenge_result == "missed"


def test_frugal_is_won_by_spreading_the_spending(game_env):
    s = game_env.state
    s.set_challenge("frugal")
    _run(s, ["nuclear"], rounds=20, per_round_cap=300)
    assert s.challenge_max_spend <= 300
    assert s.challenge_result == "won", s.challenge_message


def test_frugal_is_missed_the_round_spending_passes_300(game_env):
    s = game_env.state
    s.set_challenge("frugal")
    s.build_plant("nuclear")
    s.build_plant("nuclear")  # 400 in one round
    s.advance_round(**QUIET)
    assert s.challenge_result == "missed" and "400" in s.challenge_message


def test_nuclear_renaissance_won_without_wind_or_solar_and_missed_with_them(game_env):
    s = game_env.state
    s.set_challenge("nuclear_renaissance")
    _run(s, ["nuclear"], rounds=20)
    assert s.challenge_result == "won", s.challenge_message
    t = game_env.module.GridState()
    t.set_challenge("nuclear_renaissance")
    t.build_plant("solar")
    t.advance_round(**QUIET)
    assert t.challenge_result == "missed" and "wind or solar" in t.challenge_message


def test_a_win_banks_a_badge_and_the_best_once(game_env):
    m = game_env.module
    s = game_env.state
    s.set_challenge("net_zero_sprint")
    s.funds = 2000
    _run(s, ["hydro", "wind", "solar"], rounds=6)
    assert m.bank_challenge() is True
    assert m.bank_challenge() is False  # once per run
    record = m.runstate.career["challenges"]["net_zero_sprint"]
    assert record["wins"] == 1 and record["best"] == s.challenge_rounds
    m.render()
    text = game_env.elements["challenge-bests"].innerText
    assert "Net-Zero Sprint: Badge earned: Sprinter" in text
    assert "Coal Forever: Not earned yet" in text
    # a slower win later does not replace the best
    s.challenge_banked = False
    s.challenge_rounds = record["best"] + 3
    m.bank_challenge()
    assert m.runstate.career["challenges"]["net_zero_sprint"]["best"] == record["best"]
    assert m.runstate.career["challenges"]["net_zero_sprint"]["wins"] == 2


def test_career_challenge_records_are_validated_and_absent_by_default(game_env):
    m = game_env.module
    assert "challenges" not in m.validate_career({"runs": 1})
    good = m.validate_career({"challenges": {"frugal": {"wins": 2, "best": 71.5}, "bogus": {"wins": 1, "best": 3}}})
    assert good["challenges"] == {"frugal": {"wins": 2, "best": 71.5}}
    assert "challenges" not in m.validate_career({"challenges": {"frugal": {"wins": "x", "best": 5}}})
    assert "challenges" not in m.validate_career({"challenges": "no"})


def test_challenge_state_saves_only_when_set_and_round_trips(game_env):
    m = game_env.module
    s = game_env.state
    s.set_challenge("frugal")
    data = m.get_state()
    assert data["challenge"] == "frugal" and "challenge_result" not in data
    s.set_challenge("")
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert m.state.challenge == "frugal"
    bad = copy.deepcopy(data)
    bad.update({"challenge": "zzz", "challenge_result": "maybe", "challenge_max_spend": "x", "challenge_message": 4})
    m.load_state(bad)
    assert (m.state.challenge, m.state.challenge_result, m.state.challenge_max_spend, m.state.challenge_message) == ("", "", 0.0, "")


def test_the_button_cycles_and_locks_after_the_first_build(game_env):
    button = game_env.elements["challenge-cycle-button"]
    seen = []
    for _ in range(5):
        button.dispatch("click", None)
        seen.append(game_env.state.challenge)
    assert seen == ["net_zero_sprint", "coal_forever", "frugal", "nuclear_renaissance", ""]
    button.dispatch("click", None)
    assert button.innerText == "Challenge: Net-Zero Sprint"
    game_env.build("coal")
    assert button.disabled is True
    assert "Round 0 of 20 played" in game_env.elements["challenge-text"].innerText


def test_a_won_challenge_banks_through_the_advance_button(game_env):
    s = game_env.state
    s.set_challenge("net_zero_sprint")
    s.funds = 3000
    for _ in range(40):
        for plant in ("hydro", "hydro", "wind"):
            game_env.build(plant)
        game_env.advance_round()
        if s.challenge_result:
            break
    assert s.challenge_result == "won"
    assert game_env.module.runstate.career["challenges"]["net_zero_sprint"]["wins"] == 1
    assert game_env.elements["challenge-summary"].innerText == "Challenges: Net-Zero Sprint (won)"


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("challenge-panel", "challenge-summary", "challenge-cycle-button", "challenge-text", "challenge-bests"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-challenge-panel" and "#challenge-panel" in c["members"] for c in config["composites"])
