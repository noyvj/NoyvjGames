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


def test_undo_and_redo_walk_this_cycles_purchases(game_env):
    game = game_env.module
    game.apply_split({"repair": 2})
    game.apply_split({"recycle": 1})
    state = json.loads(game.history_state())
    assert state["done"] == 2 and state["labels"][1] == "+1 Recycling Loops (−30)"
    assert game.history_undo() is True
    assert game.chain.circularity_investment["recycle"] == 0 and game.chain.funds == 260
    assert game.history_undo() and game.chain.funds == 300 and game.chain.lifetime_investment_spend == 0
    assert game.history_undo() is False
    assert game.history_jump(2) and game.chain.funds == 230 and game.chain.buys_now[:3] == [2, 0, 1]


def test_a_cycle_a_new_buy_or_a_load_ends_the_history(game_env):
    game = game_env.module
    game.apply_split({"repair": 1})
    game_env.advance_cycle()
    assert json.loads(game.history_state())["labels"] == [] and game.history_undo() is False
    game.apply_split({"repair": 1})
    game.history_undo()
    game.apply_split({"reuse": 1})  # a new buy drops what could have been redone
    assert json.loads(game.history_state()) == {"labels": ["+1 Reuse Systems (−25)"], "done": 1}
    game.load_state(game.get_state())
    assert json.loads(game.history_state())["labels"] == []


def test_undoing_the_purchase_that_closed_the_loop_reopens_it(game_env):
    game = game_env.module
    game.chain.funds = 1000
    game.apply_split({"recycle": 10})
    assert game.chain.first_loop_closed_cycle == 1
    game.history_undo()
    assert game.chain.first_loop_closed_cycle is None and not game.chain.is_loop_closed()


def test_one_press_repeats_the_last_split_and_advances(game_env):
    game = game_env.module
    assert game.repeat_and_advance() == "nothing" and game.chain.cycle_number == 2
    game.apply_split({"repair": 2})
    game_env.advance_cycle()
    owned = game.chain.circularity_investment["repair"]
    assert game.repeat_and_advance() == "bought"
    assert game.chain.cycle_number == 4 and game.chain.circularity_investment["repair"] == owned + 2
    game.apply_split({"reuse": 1})  # already bought this cycle: it only runs it
    assert game.repeat_and_advance() == "nothing"
    assert game.chain.circularity_investment["repair"] == owned + 2 and game.chain.cycle_number == 5
