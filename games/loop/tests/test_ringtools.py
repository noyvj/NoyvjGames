"""loop_ringtools.py: the reads and purchases behind the ring tools on the Desktop and phone layouts."""

import json


def test_a_preview_leaves_the_chain_alone(game_env):
    game = game_env.module
    before = game.ring_state()
    preview = json.loads(game.preview_split(json.dumps({"repair": 3, "recycle": 1})))
    assert preview["bought"] == {"repair": 3, "recycle": 1}
    assert preview["cost"] == 90 and preview["funds"] == 210
    assert preview["fraction"] > preview["before"]["fraction"]
    assert game.ring_state() == before


def test_a_split_buys_by_the_ordinary_rules(game_env):
    game = game_env.module
    assert game.apply_split(json.dumps({"repair": 2, "reuse": 1})) == "bought"
    assert game.chain.circularity_investment == {"repair": 2, "reuse": 1, "recycle": 0}
    assert game.chain.funds == 300 - 65
    assert game_env.elements["repair-count"].innerText == "2"


def test_a_split_never_overspends_and_junk_is_ignored(game_env):
    game = game_env.module
    for junk in ("not json", "[1]", '{"gold": 5}', '{"repair": -2}', '{"repair": true}'):
        assert game.apply_split(junk) == "nothing"
    assert game.apply_split(json.dumps({"recycle": 1000})) == "bought"
    assert game.chain.circularity_investment["recycle"] == 10 and game.chain.funds == 0
    assert game.apply_split(json.dumps({"repair": 1})) == "nothing"


def test_the_last_split_is_the_latest_cycle_that_bought_anything(game_env):
    game = game_env.module
    assert game.last_split() == {}
    game.apply_split({"repair": 2})
    game_env.advance_cycle()
    game_env.advance_cycle()
    assert game.last_split() == {"repair": 2}


def test_a_goods_category_can_show_its_chain_and_compare_cycles(game_env):
    game = game_env.module
    assert "a chair" in " ".join(json.loads(game.goods_chain("furniture"))["lines"])
    assert game.goods_chain("gold") == "null" and game.goods_compare("gold") == "null"
    assert json.loads(game.goods_compare("electronics"))["rows"] == []
    game_env.advance_cycle()
    assert json.loads(game.goods_compare("electronics"))["rows"][0] == ["Circular share", "0%", "0%"]
