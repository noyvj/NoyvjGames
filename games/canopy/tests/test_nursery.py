"""R4-PC-26: seedlings from planting and tending, merged three at a time."""
import json


def test_planting_and_tending_give_seedlings(game_env):
    m = game_env.module
    game_env.select(0)
    game_env.clear()
    game_env.replant()
    assert m.tend_plot(1) is True
    assert json.loads(m.nursery_json())["rows"][0]["kinds"][0]["count"] == 2


def test_three_merge_into_the_next_kind(game_env):
    m = game_env.module
    for _ in range(9):
        m.nursery_gain("oak")
    assert m.nursery_merge("oak", 1) is False and m.nursery_merge("oak", 2) is False and m.nursery_merge("x", 0) is False
    for _ in range(3):
        assert m.nursery_merge("oak", 0) is True
    assert m.nursery_merge("oak", 1) is True
    state = json.loads(m.nursery_json())
    oak = next(r for r in state["rows"] if r["species"] == "oak")["kinds"]
    assert [k["count"] for k in oak] == [0, 0, 1] and state["merges"] == 4 and state["rare"] == 2
