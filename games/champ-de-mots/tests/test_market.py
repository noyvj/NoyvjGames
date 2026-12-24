"""L-2: the market-day boss, one stall fight per chapter."""


def _boss(env):
    import champ_boss

    return champ_boss


def _win(boss, key, special=False):
    assert boss.start_fight(key)
    turns = 0
    while boss.fight["question"] is not None:
        if special and boss.fight["charge"] >= boss.CHARGE_NEEDED:
            assert boss.arm_special()
        boss.answer_stall(boss.fight["question"]["answer"])
        turns += 1
        assert turns < 50
    return turns


def test_there_is_one_market_per_chapter_and_every_round_has_plots(game_env):
    boss = _boss(game_env)
    keys = [k for k, _t, _w in boss.chapters()]
    assert len(keys) == 8 and len(set(keys)) == 8
    for key in keys:
        for number in (1, 2, 3):
            assert boss.round_plots(key, number)
    assert [boss.round_number(hp) for hp in (12, 9, 8, 5, 4, 1)] == [1, 1, 2, 2, 3, 3]
    assert all(p.topic_type == "phonetic" for p in boss.round_plots("1", 3))


def test_winning_counts_waters_and_rewards(game_env):
    boss, module = _boss(game_env), game_env.module
    assert _win(boss, "1") == boss.BOSS_HP
    assert boss.fight["outcome"] == "won"
    assert module.practice_ledger["market"]["correct"] == boss.BOSS_HP
    assert boss.fight["watered"] > 0
    assert "market" in module.coins_state["owned"] and "fete" not in module.coins_state["owned"]
    assert "market_first" in module.achievement_ids_earned() and "market_all" not in module.achievement_ids_earned()


def test_the_special_attack_needs_three_in_a_row_and_hits_harder(game_env):
    boss = _boss(game_env)
    boss.start_fight("2")
    assert boss.arm_special() is False
    for _ in range(3):
        boss.answer_stall(boss.fight["question"]["answer"])
    hp = boss.fight["hp"]
    assert boss.arm_special() is True
    boss.answer_stall(boss.fight["question"]["answer"])
    assert boss.fight["hp"] == hp - boss.SPECIAL_DAMAGE and boss.fight["charge"] == 0
    assert _win(boss, "2", special=True) < boss.BOSS_HP


def test_losing_costs_nothing(game_env):
    boss, module = _boss(game_env), game_env.module
    boss.start_fight("3")
    before = module.get_state()["plots"]
    for _ in range(boss.BOSS_LIVES):
        assert boss.answer_stall("certainly not the answer") is False
    assert boss.fight["outcome"] == "lost" and boss.fight["question"] is None
    assert module.get_state()["plots"] == before and boss.market_wins == set()
    assert boss.start_fight("3") is True


def test_every_market_won_and_the_save_round_trip(game_env):
    boss, module = _boss(game_env), game_env.module
    for key, _title, _weeks in boss.chapters():
        _win(boss, key)
    assert {"market_first", "market_all"} <= set(module.achievement_ids_earned())
    assert "fete" in module.coins_state["owned"]
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert boss.market_wins == set() and "market_wins" not in module.get_state()
    module.load_state(saved)
    assert len(boss.market_wins) == 8 and "fete" in module.coins_state["owned"]
    module.load_state({"version": 1, "current_day": 0, "plots": {}, "market_wins": ["1", "nope", 5]})
    assert boss.market_wins == {"1"}


def test_the_panel_starts_a_fight_and_shows_the_reward_skin_in_the_shop(game_env):
    boss, module = _boss(game_env), game_env.module
    game_env.elements["market-toggle-button"].dispatch("click", None)
    game_env.elements["market-start-1-button"].dispatch("click", None)
    assert boss.fight["chapter"] == "1"
    assert "Stall strength 12 of 12" in game_env.elements["market-status"].innerText
    _win(boss, "1")
    module.render()
    game_env.elements["shop-toggle-button"].dispatch("click", None)
    assert "shop-use-market-button" in game_env.elements
    assert game_env.elements["shop-progress-line"].innerText == "Skins collected: 0 of 6."
