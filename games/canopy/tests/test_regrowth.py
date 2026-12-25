"""R4-CA-3: natural regrowth is an opt-in switch, off by default."""

import json

from gb_helpers import make_mature

PREF = "canopy-natural-regrowth"


def _core_around(m, index=7):
    for i in (1, 6, 8):
        make_mature(m, i)
    m.plots[index].clear()
    del m.contract_board[:]
    m.contract_refill_ticks = 10 ** 6  # no new contracts while the test runs


def test_it_is_off_by_default_so_a_bare_plot_stays_bare(game_env):
    m = game_env.module
    _core_around(m)
    game_env.tick(60)
    assert m.plots[7].state == m.BARE and "plot-seeding" not in game_env.elements["plot-7"].className


def test_three_mature_neighbours_seed_a_bare_plot_for_free_and_slowly(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    _core_around(m)
    income, replants = m.total_income, m.total_replants
    game_env.tick(1)
    assert "plot-seeding" in game_env.elements["plot-7"].className
    assert "seed is drifting" in game_env.elements["plot-7"].getAttribute("aria-label")
    game_env.tick(29)
    assert m.plots[7].state == m.REPLANTING and m.plots[7].replant_ticks_remaining >= 2 * m.RECOVERY_TICKS - 1
    assert m.total_replants == replants and m.total_income >= income
    game_env.tick(25)
    assert m.plots[7].state == m.RECOVERED


def test_two_neighbours_are_not_enough(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    _core_around(m)
    m.plots[8].clear()
    game_env.tick(60)
    assert m.plots[7].state == m.BARE


def test_it_rests_for_the_replant_contract_and_the_two_challenges(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    _core_around(m)
    m.contract_board.append({"type": "replant", "target": 3, "base": 0})
    game_env.tick(40)
    assert m.plots[7].state == m.BARE
    assert "Replant contract" in game_env.elements["plot-7"].getAttribute("aria-label")
    del m.contract_board[:]
    for challenge in (m.CHALLENGE_PACIFIST, m.CHALLENGE_SCORCHED):
        m.current_challenge = challenge
        assert m.regrowth_paused_reason()
        game_env.tick(40)
        assert m.plots[7].state == m.BARE
    m.current_challenge = m.CHALLENGE_NONE
    assert not m.regrowth_paused_reason()


def test_the_progress_is_never_saved(game_env):
    m = game_env.module
    game_env.set_pref(PREF, "true")
    _core_around(m)
    game_env.tick(5)
    saved = json.loads(json.dumps(m.get_state()))
    assert not any("regrow" in key for key in saved)
    m.load_state(saved)
    assert not m.regrowth_progress
