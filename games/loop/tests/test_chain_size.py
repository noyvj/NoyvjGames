"""H-25: the chain size picker (Short 30 / Standard 50 / Long 70 units a cycle), chosen before the first cycle."""
import json

from .pagefiles import page_text


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def test_the_default_is_a_standard_chain_of_50(game_env):
    chain = game_env.chain
    assert (chain.size, chain.target) == ("standard", 50.0)
    assert chain.material_need() == 50.0
    assert "chain_size" not in game_env.module.get_state()


def test_the_three_sizes_set_the_production_target(game_env):
    chain = game_env.chain
    for size, target in (("short", 30.0), ("long", 70.0), ("standard", 50.0)):
        assert chain.set_size(size)
        assert chain.target == target
        assert chain.material_need() == target
        assert chain.new_extraction_needed() == target


def test_an_unknown_size_is_refused_and_the_size_locks_after_the_first_cycle(game_env):
    chain = game_env.chain
    assert not chain.set_size("huge") and not chain.set_size(None)
    assert chain.size == "standard"
    game_env.advance_cycle()
    assert not chain.set_size("short")
    assert chain.size == "standard" and chain.target == 50.0


def test_a_cycle_produces_the_chosen_target(game_env):
    game_env.chain.set_size("short")
    game_env.advance_cycle()
    chain = game_env.chain
    assert chain.total_produced == 30.0 and chain.total_extracted == 30.0
    assert chain.circular_fraction_log == [0.0]
    # revenue 30 * 5, extraction cost 30 * 2 at x1.0
    assert chain.funds == 300.0 + 150.0 - 60.0


def test_a_short_chain_closes_with_less_and_a_long_one_needs_more(game_env):
    chain = game_env.chain
    chain.set_size("short")
    for _ in range(2):  # 2 recycling loops supply 10, 6 supply 30
        chain.funds = 5000.0
    for _ in range(6):
        game_env.invest_circularity("recycle")
    assert chain.is_loop_closed()
    chain.set_size("long")
    assert not chain.is_loop_closed()
    assert chain.circular_fraction_this_cycle() == 30.0 / 70.0


def test_buttons_choose_the_size_and_lock_after_a_cycle(game_env):
    click(game_env, "chain-size-short-button")
    assert game_env.chain.size == "short"
    assert game_env.elements["chain-size-short-button"].attributes["aria-pressed"] == "true"
    assert game_env.elements["chain-size-standard-button"].attributes["aria-pressed"] == "false"
    assert "30 units" in game_env.elements["production-display"].innerText
    assert "short chain" in game_env.elements["production-display"].innerText
    click(game_env, "chain-size-long-button")
    assert game_env.chain.size == "long" and game_env.chain.target == 70.0
    game_env.advance_cycle()
    click(game_env, "chain-size-short-button")
    assert game_env.chain.size == "long"
    assert game_env.elements["chain-size-short-button"].disabled
    assert "fixed for this chain" in game_env.elements["chain-size-status"].innerText


def test_a_new_chain_starts_standard_again(game_env):
    click(game_env, "chain-size-long-button")
    game_env.advance_cycle()
    game_env.reset_chain()
    assert (game_env.chain.size, game_env.chain.target) == ("standard", 50.0)


def test_the_score_is_also_shown_per_unit_for_other_sizes(game_env):
    chain = game_env.chain
    assert "per unit" not in game_env.elements["score-breakdown-display"].innerText
    click(game_env, "chain-size-short-button")
    assert chain.score_per_unit() == chain.score() / 30.0
    assert "per unit of target" in game_env.elements["score-breakdown-display"].innerText


def test_size_round_trips_through_a_save(game_env):
    m = game_env.module
    click(game_env, "chain-size-long-button")
    game_env.advance_cycle()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["chain_size"] == "long"
    game_env.reset_chain()
    m.load_state(saved)
    assert (game_env.chain.size, game_env.chain.target) == ("long", 70.0)
    assert game_env.chain.total_produced == 70.0


def test_an_old_save_and_a_bad_size_load_as_standard(game_env):
    m = game_env.module
    click(game_env, "chain-size-long-button")
    game_env.advance_cycle()
    saved = json.loads(json.dumps(m.get_state()))
    del saved["chain_size"]
    m.load_state(saved)
    assert game_env.chain.size == "standard" and game_env.chain.target == 50.0
    saved["chain_size"] = "gigantic"
    m.load_state(saved)
    assert game_env.chain.size == "standard"
    assert ("Chain size", "reset") in m.load_report


def test_career_records_are_labelled_by_size(game_env):
    m = game_env.module
    click(game_env, "chain-size-short-button")
    game_env.chain.funds = 5000.0
    for _ in range(6):
        game_env.invest_circularity("recycle")
    game_env.advance_cycle()
    assert "electronics" not in m.career_best  # nothing recorded under the plain key
    assert "electronics:short" in m.career_best
    lines = m.career_record_lines()
    assert len(lines) == 1 and "(short chain)" in lines[0] and "per unit" in lines[0]
    # the speed flags are tuned for the standard size only
    assert "cycle12" not in m.career_speed and "lean" not in m.career_speed
    saved = json.loads(json.dumps(m.get_state()))
    m.career_best.clear()
    m.load_state(saved)
    assert "electronics:short" in m.career_best
    # the cards count every size
    assert m.best_circular_percent("electronics") == 100.0


def test_a_bad_sized_record_key_is_dropped_on_load(game_env):
    m = game_env.module
    saved = json.loads(json.dumps(m.get_state()))
    saved["career"] = {"best": {"electronics:huge": {"best_streak": 3}, "electronics:standard": {"best_streak": 3},
                                "clothing:long": {"best_streak": 4}}}
    m.load_state(saved)
    assert set(m.career_best) == {"clothing:long"}


def test_past_chains_carry_the_size(game_env):
    m = game_env.module
    click(game_env, "chain-size-short-button")
    game_env.advance_cycle()
    game_env.reset_chain()
    assert m.past_chains[-1]["size"] == "short"
    assert "(short chain)" in m.past_chain_line(1, m.past_chains[-1])
    saved = json.loads(json.dumps(m.get_state()))
    m.past_chains.clear()
    m.load_state(saved)
    assert m.past_chains[-1]["size"] == "short"


def test_the_rival_races_the_same_target(game_env):
    m = game_env.module
    assert m.rival_funds_after(1, 30.0) == 300.0 + 30 * 5.0 - 30 * 2.0
    assert m.rival_funds_after(1) == m.rival_funds_after(1, 50.0)
    assert m.rival_extracted_after(3, 30.0) == 90.0


def test_the_markup_has_a_home_for_the_options(game_env):
    html = page_text()
    assert 'id="run-options-body"' in html and "loop_runoptions.py" in html
