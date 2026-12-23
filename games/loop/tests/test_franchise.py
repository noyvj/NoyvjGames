"""GH-10: Franchise prestige: file the chain, a permanent revenue bonus, and harder goods tiers (Vehicles, Buildings)."""
import json


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def close_and_score(env, funds=3000.0):
    """Closes the loop and runs cycles until the score passes the first bar."""
    chain = env.chain
    chain.funds = 5000.0
    for _ in range(11):
        env.invest_circularity("recycle")
    chain.funds = funds
    env.advance_cycle()
    assert chain.is_loop_closed()


def test_a_new_career_is_not_franchised_and_the_button_waits(game_env):
    m = game_env.module
    assert m.career_franchise["level"] == 0 and game_env.chain.franchise == 0
    assert game_env.elements["franchise-button"].disabled is True
    assert "close the loop" in game_env.elements["franchise-status"].innerText
    assert "franchise" not in m.get_state() and "franchise" not in m.get_state().get("career", {})
    assert game_env.elements["franchise-summary"].innerText.endswith("(level 0)")


def test_it_needs_a_closed_loop_and_the_score_bar(game_env):
    chain = game_env.chain
    chain.funds = 5000.0
    assert not chain.franchise_ready()  # a high score but the loop never closed
    for _ in range(11):
        game_env.invest_circularity("recycle")
    game_env.advance_cycle()
    chain.funds = 400.0
    game_env.module.render()
    assert chain.is_loop_closed() and not chain.franchise_ready()
    assert game_env.elements["franchise-button"].disabled is True
    assert "of 1000 needed" in game_env.elements["franchise-status"].innerText
    chain.funds = 3000.0
    game_env.module.render()
    assert chain.franchise_ready()
    assert game_env.elements["franchise-button"].disabled is False
    assert game_env.elements["franchise-button"].innerText == "Franchise now"


def test_the_bar_is_on_the_50_unit_scale(game_env):
    chain = game_env.chain
    close_and_score(game_env)
    chain.funds = 600.0  # 600 + 300 circular bonus
    assert chain.standard_score() == chain.score_per_unit() * 50.0 and chain.standard_score() == 900.0
    assert not chain.franchise_ready()
    chain.funds = 800.0
    assert chain.franchise_ready()
    # a short chain's score is scaled up to the 50-unit scale before it meets the bar
    chain.target = 30.0
    chain.funds = 560.0
    assert chain.score() == 860.0 and round(chain.standard_score(), 6) == round(860.0 / 30.0 * 50.0, 6)


def test_assisted_and_custom_chains_cannot_franchise(game_env):
    chain = game_env.chain
    close_and_score(game_env)
    chain.funds = 5000.0
    assert chain.franchise_ready()
    chain.assist_used = True
    assert not chain.franchise_ready()
    chain.assist_used = False
    chain.tuning = {"funds": 300.0, "target": 50.0, "cap": 3.0, "cost": 1.0}
    assert not chain.franchise_ready()


def test_franchising_files_the_chain_and_starts_a_better_one(game_env):
    m = game_env.module
    close_and_score(game_env)
    game_env.chain.funds = 5000.0
    done = m.chains_completed_count
    click(game_env, "franchise-button")
    assert m.career_franchise["level"] == 1
    assert game_env.chain.franchise == 1 and game_env.chain.cycle_number == 1 and game_env.chain.funds == 300.0
    assert m.chains_completed_count == done + 1 and len(m.past_chains) == 1
    assert "franchise" not in m.past_chains[-1]  # it started at level 0
    assert "level 1" in game_env.elements["franchise-message"].innerText
    assert "Vehicles" in game_env.elements["franchise-message"].innerText
    assert game_env.elements["franchise-summary"].innerText.endswith("(level 1)")
    assert game_env.chain.revenue_multiplier() == 1.15


def test_the_clicking_does_nothing_when_not_ready(game_env):
    click(game_env, "franchise-button")
    assert game_env.module.career_franchise["level"] == 0 and game_env.chain.cycle_number == 1


def test_revenue_and_export_earn_the_bonus(game_env):
    game_env.chain.franchise = 2
    before = game_env.chain.funds
    game_env.advance_cycle()  # nothing bought: 50 units sold at 5 funds x 1.30, minus the extraction cost
    assert game_env.chain.funds == before + max(0.0, 50 * 5.0 * 1.3 - 50 * 2.0)
    game_env.chain.franchise = 0
    game_env.chain.funds = 5000.0
    for _ in range(12):
        game_env.invest_circularity("recycle")
    assert game_env.chain.exportable_surplus() > 0
    base = game_env.chain.exportable_surplus() * 1.0 * game_env.module.EXPORT_PRICE_PER_UNIT
    game_env.chain.franchise = 3
    start = game_env.chain.lifetime_export_revenue
    game_env.advance_cycle()
    assert round(game_env.chain.lifetime_export_revenue - start, 6) == round(base * 1.45, 6)


def test_tiers_are_locked_until_their_franchise_level(game_env):
    chain = game_env.chain
    assert not chain.set_tier("vehicles") and not chain.set_tier("buildings") and not chain.set_tier("nope")
    assert game_env.elements["tier-vehicles-button"].disabled and "franchise 1" in game_env.elements["tier-vehicles-button"].innerText
    chain.franchise = 1
    game_env.module.render()
    assert not game_env.elements["tier-vehicles-button"].disabled and game_env.elements["tier-buildings-button"].disabled
    click(game_env, "tier-vehicles-button")
    assert chain.tier == "vehicles"
    assert "vehicles tier" in game_env.elements["production-display"].innerText
    assert "85%" in game_env.elements["tier-status"].innerText
    click(game_env, "tier-everyday-button")
    assert chain.tier == "everyday"


def test_a_harder_tier_cuts_all_circular_supply_and_locks_after_the_first_cycle(game_env):
    chain = game_env.chain
    chain.funds = 5000.0
    for _ in range(10):
        game_env.invest_circularity("recycle")
    assert chain.is_loop_closed()  # 10 x 5 = 50
    chain.franchise = 2
    assert chain.set_tier("buildings")
    assert round(chain.measure_supply("recycle"), 6) == 35.0 and not chain.is_loop_closed()
    chain.tier = "everyday"
    game_env.advance_cycle()
    assert not chain.set_tier("vehicles")


def test_tier_and_level_stack_with_challenge_mode(game_env):
    chain = game_env.chain
    chain.franchise = 1
    chain.set_tier("vehicles")
    chain.set_challenge_mode(True)
    assert round(chain.supply_multiplier(), 6) == round(0.65 * 0.85, 6)


def test_records_of_franchised_chains_have_their_own_label(game_env):
    m = game_env.module
    chain = game_env.chain
    chain.franchise = 1
    chain.set_tier("vehicles")
    chain.funds = 5000.0
    for _ in range(14):
        game_env.invest_circularity("recycle")
    game_env.advance_cycle()
    assert "electronics" not in m.career_best and "electronics:franchise" in m.career_best
    assert m.career_speed == set()
    lines = m.career_record_lines()
    assert len(lines) == 1 and "(franchise chain)" in lines[0]
    assert m.best_circular_percent("electronics") > 0  # the cards count every kind of chain


def test_franchise_survives_a_new_chain_and_round_trips(game_env):
    m = game_env.module
    close_and_score(game_env)
    game_env.chain.funds = 5000.0
    click(game_env, "franchise-button")
    click(game_env, "tier-vehicles-button")
    game_env.advance_cycle()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["franchise"] == 1 and saved["goods_tier"] == "vehicles" and saved["career"]["franchise"] == 1
    assert "(franchise 1)" not in "".join(m.past_chain_line(1, r) for r in m.past_chains)
    game_env.reset_chain()
    assert game_env.chain.franchise == 1 and m.career_franchise["level"] == 1  # new chains start franchised
    m.career_franchise["level"] = 0
    m.load_state(saved)
    assert m.career_franchise["level"] == 1 and game_env.chain.franchise == 1 and game_env.chain.tier == "vehicles"
    assert m.load_report == []
    rec = m.past_chain_record()
    assert rec["franchise"] == 1 and rec["tier"] == "vehicles"
    assert "(franchise 1)" in m.past_chain_line(1, rec) and "vehicles tier" in m.past_chain_line(1, rec)


def test_bad_saved_values_load_as_unfranchised(game_env):
    m = game_env.module
    saved = json.loads(json.dumps(m.get_state()))
    for bad in (7, -1, "2", True, 1.5):
        saved["franchise"] = bad
        saved["career"] = {"franchise": bad}
        m.load_state(saved)
        assert game_env.chain.franchise == 0 and m.career_franchise["level"] == 0
    saved["franchise"] = 1
    saved["goods_tier"] = "buildings"  # needs franchise 2
    m.load_state(saved)
    assert game_env.chain.tier == "everyday"
    assert ("Goods tier", "reset") in m.load_report
    saved["goods_tier"] = "spaceships"
    m.load_state(saved)
    assert game_env.chain.tier == "everyday"


def test_the_top_level_has_no_bar_and_an_empty_slot_starts_franchised(game_env):
    m = game_env.module
    m.career_franchise["level"] = 3
    click(game_env, "slot-1-button")
    assert game_env.chain.franchise == 3 and game_env.chain.franchise_bar() is None
    assert not game_env.chain.franchise_ready()
    assert "top level" in game_env.elements["franchise-status"].innerText
