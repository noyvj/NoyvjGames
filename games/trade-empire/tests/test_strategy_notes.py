"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def check_where(env):
    game = env.module
    ferrum = game.colony_states["ferrum"]
    price = game.current_sell_price("ore")
    env.load("1")
    env.depart("helion", "1")  # nobody there needs ore
    need = game.colony_states["helion"].need_satisfaction
    env.tick(5)
    assert env.total_profit == 10 * price and game.colony_states["helion"].need_satisfaction < need
    for satisfaction, load in ((0.0, 5), (0.5, 10), (1.0, 15)):
        ferrum.need_satisfaction = satisfaction
        assert ferrum.cargo_capacity() == load


def check_prices(env):
    game = env.module
    game.apply_market_sale("ore", 10)
    assert abs(game.market_multiplier["ore"] - 0.9) < 1e-9
    for _ in range(10):
        game.recover_market()
    assert abs(game.market_multiplier["ore"] - 1.0) < 1e-9
    game.apply_market_sale("ore", 500)
    assert abs(game.market_multiplier["ore"] - 0.3) < 1e-9
    assert game.TICK_INTERVAL_MS == 1000


def check_triangle(env):
    game = env.module
    game.total_profit = 2 * game.automation_cost()
    env.automate("1")  # starts on Aurum
    env.automate("4")  # starts on Cryo
    fed = set()
    for _ in range(40):
        env.tick()
        fed |= {cid for cid, state in game.colony_states.items() if state.cumulative_delivered > 0}
    assert fed == {"aurum", "verdant", "ferrum", "cryo", "helion"}


def check_slots(env):
    game = env.module
    game.unlocked_research.add("galaxy_expansion")
    game.fleet_priority_enabled = True
    game.ships["1"].automated = game.ships["2"].automated = True
    assert game.endgame_criteria_met() and not game.ships["3"].automated
    game.unlocked_research.add("automation_slot")
    assert not game.endgame_criteria_met()


def check_fork(env):
    nodes = env.module.RESEARCH_NODES
    for auto in ("auto_efficiency", "auto_efficiency_2"):
        assert nodes[auto]["excludes"] == ("market_insight", "market_insight_2")
    assert nodes["auto_efficiency"]["requires"] == "automation_slot_2"
    assert nodes["market_insight"]["requires"] == "automation_slot_2"
    assert env.module.AUTO_EFFICIENCY_BONUS == 0.10
    assert env.module.MARKET_INSIGHT_RECOVERY_MULTIPLIER == 1.5
    assert env.module.MARKET_INSIGHT_2_DECAY_MULTIPLIER == 0.7


def check_hulls(env):
    game = env.module
    ship = game.ships["5"]
    ship.purchased = True
    for fast_ships in (False, True):
        if fast_ships:
            game.unlocked_research.add("fast_ships")
        rates = {}
        for name in ("balanced", "cargo", "fast"):
            ship.archetype, ship.location, ship.cargo_qty, ship.cargo_good = name, "aurum", 0, None
            assert ship.load() and ship.depart("ferrum")
            rates[name] = ship.cargo_qty / ship.transit_total_ticks
        assert max(rates, key=rates.get) == "cargo", rates
        assert game.SHIP_ARCHETYPES["cargo"]["ticks"] == 1


def check_posts(env):
    game = env.module
    assert game.TRADE_POST_COST == 400 and game.TRADE_POST_INCOME_PER_TICK == 2
    game.total_profit = 10_000
    assert not game.can_build_trade_post()
    game.ships["1"].automated = game.ships["2"].automated = True
    assert game.build_trade_post()
    assert not game.can_build_trade_post()  # one system reachable, one post


def check_develop(env):
    game = env.module
    colony = game.colony_states["aurum"]
    before = (colony.output_multiplier(), colony.need_satisfaction)
    colony.deliver(99)
    assert not colony.is_developed()
    colony.deliver(1)
    assert colony.is_developed() and colony.secondary_need() == "energy"
    colony.need_satisfaction = colony.secondary_need_satisfaction = before[1]
    assert colony.output_multiplier() > before[0]
    assert game.SPECIALIZATION["aurum"]["decay_multiplier"] > 1
    colony.secondary_need_satisfaction = 0.0
    assert colony.output_multiplier() < game.SPECIALIZATION["aurum"]["output_bonus"] + 1


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_where_to_sell(game_env):
    check_where(game_env)


def test_prices(game_env):
    check_prices(game_env)


def test_triangle(game_env):
    check_triangle(game_env)


def test_slots(game_env):
    check_slots(game_env)


def test_fork(game_env):
    check_fork(game_env)


def test_hulls(game_env):
    check_hulls(game_env)


def test_posts(game_env):
    check_posts(game_env)


def test_develop(game_env):
    check_develop(game_env)
