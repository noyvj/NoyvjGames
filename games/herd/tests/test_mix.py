"""F-8: the work split. Offered after poultry unlocks, starts even (changing nothing), moves output and methane, is
saved only when on, and never changes what the coupling ratio means."""
import pytest


def unlock(env):
    g = env.module
    env.farm.loadout = "poultry_start"
    env.farm.funds += 2000
    for _ in range(6):
        env.grow_herd()
    for _ in range(10):
        env.farm.grow_poultry()
    assert env.farm.poultry_unlocked() and env.farm.poultry_size == 10
    g.render()
    return env.farm


def test_off_by_default_and_hidden_until_poultry_unlocks(game_env):
    g = game_env.module
    assert game_env.farm.mix is None and "farm_mix" not in g.get_state()
    assert game_env.elements["mix-box"].innerHTML == ""
    assert g.set_mode("mix", True) is False and game_env.farm.mix is None
    unlock(game_env)
    assert 'data-act="toggle:mix"' in game_env.elements["mix-box"].innerHTML


def test_the_even_split_changes_nothing(game_env):
    g = game_env.module
    farm = unlock(game_env)
    before = (farm.income_breakdown()["total"], farm.methane_this_round(), farm.coupling_ratio())
    assert g.set_mode("mix", True) is True and farm.mix == g.MIX_EVEN
    assert (farm.income_breakdown()["total"], farm.methane_this_round(), farm.coupling_ratio()) == pytest.approx(before)


def test_more_time_means_more_output_and_more_methane_for_that_segment(game_env):
    g = game_env.module
    farm = unlock(game_env)
    g.set_mode("mix", True)
    even = farm.income_breakdown()
    ratio = farm.coupling_ratio()
    methane = farm.methane_this_round()
    for _ in range(3):
        assert g.move_work("poultry", 1) is True
    assert sum(farm.mix) == 100 and farm.mix[1] == 48
    moved = farm.income_breakdown()
    assert moved["poultry"] > even["poultry"] and moved["herd_income"] < even["herd_income"]
    cattle, poultry, _plant = g.mix_factors(farm)
    assert poultry > 1 > cattle
    assert farm.methane_this_round() == pytest.approx(
        farm.herd_size * ratio * g.herd_methane_factor(farm) + farm.poultry_size * farm.poultry_coupling_ratio() * poultry)
    assert farm.methane_this_round() != pytest.approx(methane)
    assert farm.coupling_ratio() == ratio


def test_no_segment_goes_under_the_minimum(game_env):
    g = game_env.module
    farm = unlock(game_env)
    g.set_mode("mix", True)
    while g.move_work("cattle", 1):
        pass
    assert farm.mix == [80, g.MIX_MIN_SHARE, g.MIX_MIN_SHARE]
    assert g.move_work("plant", -1) is False


def test_the_bars_and_table_name_every_segment(game_env):
    g = game_env.module
    unlock(game_env)
    g.set_mode("mix", True)
    g.render()
    html = game_env.elements["mix-box"].innerHTML
    for label in ("Beef and dairy", "Poultry", "Plant-based", "Income", "Methane", "Care"):
        assert label in html
    assert 'data-act="mix:plant:+1"' in html and "mix-bar" in html


def test_saved_only_when_on_and_checked_on_load(game_env):
    g = game_env.module
    farm = unlock(game_env)
    g.set_mode("mix", True)
    g.move_work("plant", 1)
    state = g.get_state()
    assert state["farm_mix"] == farm.mix
    g.load_state(dict(state, farm_mix=[90, 5, 5]))
    assert game_env.farm.mix is None
    g.load_state(state)
    assert game_env.farm.mix == state["farm_mix"]
    state.pop("farm_mix")
    g.load_state(state)
    assert game_env.farm.mix is None
    assert g.set_mode("mix", False) is False


def test_the_button_presses_work_through_the_panel(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    from browser_helpers import open_game
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.evaluate("""window.pyodide.runPython("runstate.farm.loadout = 'poultry_start'; render()")""")
        page.evaluate("document.getElementById('modes-panel').open = true")
        page.click("#mix-box input")
        page.click("#mix-box [data-act='mix:poultry:+1']")
        assert "38%" in page.inner_text("#mix-box")
        assert page.evaluate("document.activeElement.getAttribute('data-act')") == "mix:poultry:+1"
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        assert page.errors == []
        browser.close()
