"""L-1 (the part the owner approved, La3): cosmetic decor bought with watering coins."""


def test_decor_costs_coins_once_and_is_saved(game_env):
    module = game_env.module
    assert module.buy_decor("fountain") == "poor"
    module.coins_state["earned"] = 50
    assert module.buy_decor("fountain") == "bought"
    assert module.coin_balance() == 10
    assert module.buy_decor("fountain") == "owned" and module.coin_balance() == 10
    assert module.buy_decor("moat") == "unknown"
    saved = module.get_state()
    assert saved["coins"]["decor"] == ["fountain"]
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.decor_owned == []
    module.load_state(saved)
    assert module.decor_owned == ["fountain"] and module.coin_balance() == 10


def test_a_save_without_decor_is_unchanged(game_env):
    module = game_env.module
    old = {"earned": 40, "spent": 15, "owned": ["clay"], "equipped": "clay"}
    module.load_state({"version": 1, "current_day": 0, "plots": {}, "coins": old})
    assert module.get_state()["coins"] == old


def test_damaged_decor_is_dropped(game_env):
    module = game_env.module
    module.load_state({"version": 1, "current_day": 0, "plots": {},
                       "coins": {"earned": 9, "decor": ["fence", "fence", "moat", 7, None]}})
    assert module.decor_owned == ["fence"]


def test_the_shop_lists_and_sells_decor(game_env):
    module = game_env.module
    module.coins_state["earned"] = 6
    game_env.elements["shop-toggle-button"].dispatch("click", None)
    assert game_env.elements["shop-decor-flowers-button"].disabled is True
    game_env.elements["shop-decor-fence-button"].dispatch("click", None)
    assert module.decor_owned == ["fence"]
    headings = [c.innerText for c in game_env.elements["shop-decor-list"].children]
    assert any(h.startswith("Farm decor: 1 of 10 collected.") for h in headings)


def test_decor_never_touches_the_plots(game_env):
    module = game_env.module
    before = module.get_state()["plots"]
    module.coins_state["earned"] = 500
    for piece in module.DECOR:
        module.buy_decor(piece[0])
    assert module.get_state()["plots"] == before
