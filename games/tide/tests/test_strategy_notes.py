"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _town(env, funds=100_000, **capacity):
    state = env.module.SettlementState()
    state.funds = funds
    for category, count in capacity.items():
        for _ in range(count):
            assert state.invest(category)
    state.season_invested = set()
    return state


def check_lag(env):
    state = _town(env, output=20)
    state.advance_season()
    assert state.acidity == 40 and state.fish_yield_multiplier() == 1.0
    state.advance_season()
    assert state.fish_yield_multiplier() == 1.0
    state.advance_season()
    assert state.fish_yield_multiplier() < 1.0
    hard = _town(env, output=20)
    hard.hard_lag_mode = True
    for _ in range(5):
        hard.advance_season()
        assert hard.fish_yield_multiplier() == 1.0
    hard.advance_season()
    assert hard.fish_yield_multiplier() < 1.0


def check_acidity(env):
    state = _town(env, output=3, reduction=4)
    state.acidity = 10.0
    state.advance_season()
    assert state.acidity == 10.0
    clean = _town(env, reduction=8)
    clean.advance_season()
    assert clean.acidity == 0.0


def check_tiers(env):
    state = _town(env)
    seen = []
    for units in range(16):
        state.capacity["adaptation"] = units
        seen.append(state.dampening_fraction())
    assert seen == [0.0] * 3 + [0.3] * 3 + [0.6] * 4 + [0.9] * 5 + [0.95]


def check_early(env):
    early, late = _town(env, adaptation=6), _town(env)
    for season in range(12):
        if season == 8:
            for _ in range(6):
                late.invest("adaptation")
        early.advance_season()
        late.advance_season()
    assert early.sea_level == late.sea_level == 60
    assert early.cumulative_damage < late.cumulative_damage


def check_balance(env):
    state = _town(env)
    for expected in (1.1, 1.2, 1.3, 1.3):
        for category in ("output", "reduction", "adaptation"):
            state.invest(category)
        assert state.balance_multiplier() == expected
        state.advance_season()
    state.invest("output")
    state.advance_season()
    assert state.balance_streak == 0 and state.balance_multiplier() == 1.0


def check_mix(env):
    state = _town(env, output=10)
    state.acidity_history = [25.0] * 3
    fishing, mixed, industry = (state.output_mix_preview(mix) for mix in ("fishing", "mixed", "industry"))
    assert fishing[0] == 30 and industry[0] == 60 and fishing[0] < mixed[0] < industry[0]
    assert abs(industry[1] - fishing[1] * 1.4) < 1e-9 and fishing[1] < mixed[1] < industry[1]


def check_retreat(env):
    state = _town(env, adaptation=3)
    funds = state.funds
    assert state.managed_retreat() and funds - state.funds == 100
    assert abs(state.dampening_fraction() - (1 - 0.7 * 0.8)) < 1e-9
    assert state.managed_retreat()
    assert abs(state.dampening_fraction() - (1 - 0.7 * 0.6)) < 1e-9
    assert not state.managed_retreat()


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_lag(game_env):
    check_lag(game_env)


def test_acidity(game_env):
    check_acidity(game_env)


def test_tiers(game_env):
    check_tiers(game_env)


def test_early(game_env):
    check_early(game_env)


def test_balance(game_env):
    check_balance(game_env)


def test_mix(game_env):
    check_mix(game_env)


def test_retreat(game_env):
    check_retreat(game_env)
