"""GH-7 Daily Seed chain: the same scenario for a UTC date, played on a side chain for DAILY_CYCLES cycles, with a personal
best per date kept in the browser and never in a save."""

import pytest

DAY = "2026-12-24"


def play(env, cycles=None, buy=()):
    cycles = cycles or env.module.DAILY_CYCLES
    for _ in range(cycles):
        for measure in buy:
            env.invest_circularity(measure)
        env.advance_cycle()


def test_a_date_fixes_the_scenario(game_env):
    scenario = game_env.module.daily_scenario(DAY)
    assert scenario == game_env.module.daily_scenario(DAY)
    assert scenario["seed"].startswith("LOOP-")
    assert scenario["category"] in game_env.module.GOODS_CATEGORIES
    assert scenario["damage"] in game_env.module.DAILY_DAMAGE_PCTS
    days = {str(game_env.module.daily_scenario(f"2027-01-{n:02d}")["plan"]) for n in range(1, 15)}
    assert len(days) > 7


@pytest.mark.parametrize("day", [f"2027-02-{n:02d}" for n in range(1, 29)])
def test_every_day_has_one_of_each_shock_inside_the_run(game_env, day):
    plan = game_env.module.daily_scenario(day)["plan"]
    assert sorted(s["kind"] for s in plan.values()).count("port_strike") == 3
    assert len(plan) == 5 and min(plan) >= 2 and max(plan) <= game_env.module.DAILY_CYCLES


def test_starting_sets_the_own_chain_aside(game_env):
    own = game_env.chain
    game_env.invest_circularity("repair")
    game_env.module.on_daily_start(DAY)
    scenario = game_env.module.daily_scenario(DAY)
    chain = game_env.chain
    assert chain is not own and chain.funds == game_env.module.STARTING_FUNDS
    assert chain.damage_fraction() == pytest.approx(scenario["damage"] / 100)
    assert chain.lifetime_circular_fraction() == 0 and chain.total_extracted == 0
    assert chain.goods_category == scenario["category"]
    assert "same scenario" in game_env.elements["puzzle-goal"].innerText
    state = game_env.module.get_state()
    assert state["circularity_investment"]["repair"] == 1 and state["cycle_number"] == 1
    game_env.elements["puzzle-leave-button"].dispatch("click", None)
    assert game_env.chain is own


def test_a_bad_date_starts_nothing(game_env):
    own = game_env.chain
    for text in ("", "today", "2026-13-01", "2026-02-30"):
        game_env.module.on_daily_start(text)
    assert game_env.chain is own


def test_the_days_shocks_apply(game_env):
    game_env.module.on_daily_start(DAY)
    plan = game_env.module.daily_scenario(DAY)["plan"]
    seen = {}
    for _ in range(game_env.module.DAILY_CYCLES):
        seen[game_env.chain.cycle_number] = game_env.chain.active_shock()
        game_env.advance_cycle()
    assert {c: s for c, s in seen.items() if s} == plan
    assert "day's own calendar" in game_env.elements["shock-status"].innerText


def test_finishing_keeps_the_best_and_nothing_else(game_env):
    game_env.module.on_daily_start(DAY)
    play(game_env)
    first = game_env.module.load_bests()[DAY]
    assert first["score"] == round(game_env.chain.score())
    assert "Day finished" in game_env.elements["puzzle-progress"].innerText
    funds = game_env.chain.funds
    game_env.advance_cycle()  # a finished day stops
    assert game_env.chain.funds == funds and len(game_env.chain.circular_fraction_log) == game_env.module.DAILY_CYCLES

    game_env.elements["puzzle-retry-button"].dispatch("click", None)
    assert game_env.chain.cycle_number == 1
    play(game_env, buy=("recycle",))
    assert game_env.module.load_bests()[DAY]["score"] > first["score"]
    state = game_env.module.get_state()
    assert state["achievements_earned"] == [] and "career" not in state and "past_chains" not in state
    assert state["cycle_number"] == 1


def test_a_worse_or_assisted_run_does_not_replace_the_best(game_env):
    game_env.module.on_daily_start(DAY)
    play(game_env, buy=("recycle",))
    best = game_env.module.load_bests()[DAY]["score"]
    game_env.module.on_daily_start(DAY)
    play(game_env)
    assert game_env.module.load_bests()[DAY]["score"] == best
    game_env.module.on_daily_start(DAY)
    game_env.chain.set_assist("hints")
    for _ in range(game_env.module.DAILY_CYCLES):
        game_env.chain.funds += 500
        game_env.invest_circularity("recycle")
        game_env.advance_cycle()
    assert game_env.module.load_bests()[DAY]["score"] == best
    assert "not kept" in game_env.elements["puzzle-progress"].innerText


def test_stored_bests_are_cleaned(game_env):
    keep = game_env.module.DAILY_KEEP
    raw = {f"2027-03-{n:02d}": {"score": n, "pct": 10, "closed": 99} for n in range(1, 32)}
    raw.update({"nonsense": {"score": 1, "pct": 1}, "2027-04-01": {"score": "x", "pct": 1}, "2027-04-02": {"score": 1, "pct": 200}})
    clean = game_env.module.clean_bests(raw)
    assert len(clean) == keep and "2027-03-31" in clean and "2027-03-01" not in clean
    assert clean["2027-03-31"]["closed"] is None
    assert game_env.module.clean_bests([1]) == {}


def test_earlier_days_are_listed_beside_the_best(game_env):
    game_env.module.save_bests({"2026-12-23": {"score": 700, "pct": 20, "closed": None}})
    assert "2026-12-23 700" in game_env.module.best_text(DAY)


def test_a_load_ends_the_daily(game_env):
    saved = game_env.module.get_state()
    game_env.module.on_daily_start(DAY)
    game_env.module.load_state(saved)
    assert game_env.chain.puzzle is None and game_env.chain.shock_plan is None
