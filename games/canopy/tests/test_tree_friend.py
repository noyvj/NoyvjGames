"""R4-PC-27: the adopted tree's favourite, dislike and friendship."""
import json


def _adopt(game_env, index=0):
    game_env.select(index)
    game_env.module.on_adopt_plot()


def test_tastes_differ_and_are_fixed(game_env):
    m = game_env.module
    for index in range(36):
        favourite, dislike = m.tree_tastes(index)
        assert favourite != dislike and m.tree_tastes(index) == (favourite, dislike)


def test_gifts_raise_friendship_once_a_season(game_env):
    m = game_env.module
    assert m.give_gift("water") == ""  # nothing adopted
    _adopt(game_env)
    assert m.tend_plot(0) is True
    favourite, dislike = m.tree_tastes(0)
    assert m.gift_stock() == 1
    assert m.give_gift(dislike) == "dislike" and m.gift_stock() == 1
    assert m.give_gift(favourite) == "favourite" and m.plots[0].friendship == 2 and m.gift_stock() == 0
    m.grove_set("gift_stock", 3)
    assert m.give_gift(favourite) == ""  # this season already
    m.forest_tick = m.SEASON_CYCLE_TICKS * 3
    assert m.give_gift(favourite) == "favourite" and json.loads(m.friend_json())["hearts"] == 4


def test_it_saves_grows_and_ends_with_the_tree(game_env):
    m = game_env.module
    _adopt(game_env)
    m.plots[0].friendship = m.FRIENDSHIP_MAX
    state = m.get_state()
    m.reset_session()
    m.load_state(state)
    assert m.plots[0].friendship == 10 and m.plots[1].friendship == 0
    game_env.tick(10)
    assert m.plots[0].value > m.plots[1].value
    m.plots[0].clear()
    assert m.plots[0].friendship == 0
