"""R4-PG-22: the Continental Grid endgame."""
from .deck_helpers import body, press


def _open(game_env):
    m = game_env.module
    m.book_set("cont:open", 1)
    m.render()
    return m


def test_locked_until_round_twenty(game_env):
    m = game_env.module
    m.render()
    assert not m.continent_open() and "reach round 20" in body(game_env, "continent-panel")
    press(game_env, "continent-panel", "continent-run", "1")
    assert m.seasons_run() == 0
    m.state.round_number = 20
    m.open_the_continent()
    m.state = m.GridState()
    assert m.continent_open()


def test_seasons_deliver_and_upgrades_spend(game_env):
    m = _open(game_env)
    assert m.levels()["coast"] == 1 and m.bank() == 0
    press(game_env, "continent-panel", "continent-run", "10")
    assert m.seasons_run() == 10 and m.bank() == m.delivered() == 500000
    before = m.season_output()
    press(game_env, "continent-panel", "continent-up", "plains")
    assert m.levels()["plains"] == 1 and m.bank() == 200000 and m.season_output() > before
    assert not m.upgrade("north") and not m.upgrade("nowhere")
    assert m.delivered() == 500000


def test_every_mark_is_reachable_by_buying_the_best_step(game_env):
    m = _open(game_env)
    seasons = 0
    while len(m.badges_earned()) < len(m.BADGES) and seasons < 400:
        m.run_seasons(1)
        seasons += 1
        while m.best_upgrade():
            m.upgrade(m.best_upgrade())
    m.keep_badges()
    assert len(m.badges_earned()) == len(m.BADGES), seasons
    assert m.delivered() > 1e12 and seasons < 200
    assert set(m.levels().values()) == {m.MAX_LEVEL} and m.best_upgrade() is None
    m.render()
    assert "complete" in body(game_env, "continent-panel")


def test_progress_is_in_the_career_book_and_leaves_the_grid_alone(game_env):
    m = _open(game_env)
    funds = m.state.funds
    press(game_env, "continent-panel", "continent-run", "1")
    assert m.state.funds == funds
    saved = m.get_state()
    assert saved["career"]["book"]["cont:seasons"] == 1
    m.career["book"] = {}
    m.load_state(saved)
    assert m.seasons_run() == 1


def test_large_numbers_read_well(game_env):
    m = game_env.module
    assert m.big(1234) == "1,234" and m.big(5.2e9) == "5.20 billion" and m.big(2e12) == "2.00 trillion"
