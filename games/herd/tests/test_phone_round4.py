"""Herd's phone items of 2026-12-25: R4-HEMO-10 (undo the last lever bought)."""


def test_the_last_lever_bought_can_be_taken_back(game_env):
    farm, run = game_env.farm, game_env.module
    farm.funds = 500.0
    env = game_env.elements
    assert run.buy_undo_label() == ""
    env["grow-herd-button"].dispatch("click", None)
    env["feed-invest-button"].dispatch("click", None)
    assert farm.decoupling_investment["feed"] == 1
    assert run.buy_undo_label().startswith("Bought Feed Additives for ")
    run.on_undo_buy()
    assert farm.decoupling_investment["feed"] == 0 and farm.herd_size == 1
    assert [e[1] for e in farm.lever_log] == ["herd"]
    assert run.buy_undo_label() == ""          # one level: nothing further back


def test_undo_gives_back_exactly_the_funds_of_a_bulk_buy_and_ends_at_the_round(game_env):
    farm, run = game_env.farm, game_env.module
    farm.funds = 500.0
    env = game_env.elements
    env["bulk-5-button"].dispatch("click", None)
    env["grow-herd-button"].dispatch("click", None)
    assert farm.herd_size == 5 and "x5" in run.buy_undo_label()
    run.on_undo_buy()
    assert farm.herd_size == 0 and round(farm.funds, 2) == 500.0 and farm.lever_log == []
    env["grow-herd-button"].dispatch("click", None)
    env["advance-round-button"].dispatch("click", None)
    assert run.buy_undo_label() == ""
    herd = farm.herd_size
    run.on_undo_buy()
    assert farm.herd_size == herd


def test_a_loaded_save_forgets_the_purchase(game_env):
    farm, run = game_env.farm, game_env.module
    farm.funds = 500.0
    game_env.elements["grow-herd-button"].dispatch("click", None)
    run.load_state(run.get_state())
    assert run.buy_undo_label() == ""


def test_the_costs_ahead_follow_the_real_prices(game_env):
    farm, run, m = game_env.farm, game_env.module, game_env.module
    farm.funds = 500.0
    herd = [m.HERD_GROWTH_COST + i * m.HERD_GROWTH_COST_SLOPE for i in range(5)]
    assert run.lever_costs_line("herd") == f"Next 5 buys cost {', '.join(f'{c:g}' for c in herd)}: {sum(herd):g} in all. You have 500."
    assert farm.herd_size == 0                                    # looking never buys
    assert run.lever_costs_line("feed").startswith(f"Next 5 buys cost {farm.decoupling_cost('feed'):g}, ")
    assert run.lever_costs_line("pivot").startswith(f"Next 5 buys cost {m.PLANT_PIVOT_COST:g}, ")
