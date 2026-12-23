"""GH-6 Chain Puzzle Mode: the levels are solvable at par, the player's own chain and save are untouched while a puzzle
is played, and stars are kept."""
import copy
import itertools
import json


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def play(env, order, cycles):
    """Each cycle: buy as much as the funds cover, kind by kind in `order`, then advance."""
    for _ in range(cycles):
        chain = env.chain
        for kind in order:
            chain.invest_many(kind, 999)
        env.advance_cycle()
        if env.chain.puzzle_outcome():
            break
    return env.chain.puzzle_outcome(), len(env.chain.circular_fraction_log)


def best_greedy(env, level):
    env.module.career_puzzles.update({lv["id"]: {"stars": 1, "cycles": 9} for lv in env.module.PUZZLES})  # all open
    best = None
    for order in itertools.permutations(level["allowed"]):
        env.module.on_puzzle_start(level["id"])
        outcome, used = play(env, order, level["limit"])
        if outcome == "won" and (best is None or used < best[0]):
            best = (used, order)
    return best


def test_every_level_can_be_solved_at_par(game_env):
    for level in game_env.module.PUZZLES:
        if level["bottleneck"]:
            continue  # widening is part of the answer: tests/test_bottleneck.py plays those
        best = best_greedy(game_env, level)
        assert best is not None and best[0] == level["par"] <= level["limit"], (level["id"], best)


def test_every_fifth_level_adds_a_rule(game_env):
    for i, level in enumerate(game_env.module.PUZZLES, 1):
        assert (level["kind"] != "level") == (i % 5 == 0), level["id"]


def test_the_players_chain_and_save_are_untouched_by_a_puzzle(game_env):
    m = game_env.module
    game_env.invest_circularity("repair")
    game_env.advance_cycle()
    before = copy.deepcopy(m.get_state())
    real = game_env.chain
    m.on_puzzle_start("first_link")
    assert game_env.chain is not real and game_env.chain.funds == 200
    play(game_env, ("recycle",), 3)
    assert game_env.chain.puzzle_outcome() == "won"
    after = m.get_state()
    stars = after["career"].pop("puzzles")  # the stars are the one thing a puzzle leaves behind
    if not after["career"]:
        del after["career"]
    before.get("career", {}).pop("puzzles", None)
    assert after == before and stars == {"first_link": {"stars": 3, "cycles": 1}}
    click(game_env, "puzzle-leave-button")
    assert game_env.chain is real and game_env.elements["puzzle-bar"].hidden is True
    assert game_env.elements["reset-chain-button"].disabled is False
    assert game_env.elements["advance-cycle-button"].disabled is False


def test_nothing_is_earned_or_filed_inside_a_puzzle(game_env):
    m = game_env.module
    earned = m.achievement_ids_earned()
    m.on_puzzle_start("first_link")
    play(game_env, ("recycle",), 1)
    assert m.achievement_ids_earned() == earned
    assert m.career_best == {} and m.career_closed_categories == set()
    game_env.reset_chain()
    assert game_env.chain.puzzle is not None and m.past_chains == []
    assert m.switch_slot(1) is False


def test_a_puzzle_only_sells_what_it_allows(game_env):
    m = game_env.module
    m.career_puzzles["first_link"] = {"stars": 3, "cycles": 1}
    m.on_puzzle_start("only_reuse")
    el = game_env.elements
    assert el["repair-invest-button"].disabled and el["trade-link-invest-button"].disabled
    assert not el["reuse-invest-button"].disabled and el["culture-invest-button"].disabled
    game_env.invest_circularity("repair")
    game_env.invest_trade_link()
    assert game_env.chain.circularity_investment["repair"] == 0 and game_env.chain.trade_link_investment == 0
    assert game_env.chain.can_choose_mode() is False
    game_env.select_goods_category("clothing")
    assert game_env.chain.goods_category == "electronics"


def test_running_out_of_cycles_fails_and_retry_starts_again(game_env):
    m = game_env.module
    m.on_puzzle_start("first_link")
    for _ in range(8):
        game_env.advance_cycle()
    assert game_env.chain.puzzle_outcome() == "failed" and len(game_env.chain.circular_fraction_log) == 6
    assert "Out of cycles" in game_env.elements["puzzle-progress"].innerText
    assert game_env.elements["advance-cycle-button"].disabled
    click(game_env, "puzzle-retry-button")
    assert game_env.chain.cycle_number == 1 and not game_env.elements["advance-cycle-button"].disabled
    assert m.career_puzzles == {}


def test_the_extraction_budget_fails_a_slow_answer(game_env):
    m = game_env.module
    m.career_puzzles.update({i: {"stars": 1, "cycles": 9} for i in ("first_link", "only_reuse", "repair_town", "bought_in")})
    m.on_puzzle_start("small_footprint")
    for _ in range(4):
        game_env.advance_cycle()
    assert game_env.chain.puzzle_outcome() == "failed"
    assert "extraction limit" in game_env.elements["puzzle-progress"].innerText


def test_later_levels_open_as_levels_are_finished(game_env):
    m = game_env.module
    assert [m.puzzle_unlocked(lv["id"]) for lv in m.PUZZLES[:5]] == [True, True, True, False, False]
    m.on_puzzle_start("bought_in")
    assert game_env.chain.puzzle is None
    m.career_puzzles["first_link"] = {"stars": 1, "cycles": 3}
    assert m.puzzle_unlocked("bought_in")


def test_stars_are_saved_and_loading_returns_to_your_own_chain(game_env):
    m = game_env.module
    m.on_puzzle_start("first_link")
    play(game_env, ("recycle",), 1)
    saved = json.loads(json.dumps(m.get_state()))
    m.on_puzzle_start("first_link")
    m.load_state(copy.deepcopy(saved))
    assert game_env.chain.puzzle is None and game_env.elements["puzzle-bar"].hidden is True
    assert m.career_puzzles == {"first_link": {"stars": 3, "cycles": 1}} and m.get_state() == saved
    bad = copy.deepcopy(saved)
    bad["career"]["puzzles"] = {"first_link": {"stars": 7, "cycles": 1}, "nope": {"stars": 1, "cycles": 1}, "only_reuse": 3}
    m.load_state(bad)
    assert m.career_puzzles == {}
    view = m.levels_view()
    assert len(view["levels"]) == len(m.PUZZLES) and view["state"] == {"done": [], "best": {}}
