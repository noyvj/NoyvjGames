"""H-24 (Loop's part): the list behind the shared "next up" achievement chip."""


def test_the_list_carries_progress_and_marks_the_silent_ones_hidden(game_env):
    rows = game_env.module.next_up_list()
    by_id = {r["id"]: r for r in rows}
    assert len(rows) == len(game_env.module.ACHIEVEMENTS)
    assert all(by_id[i]["hidden"] for i in game_env.module.SILENT_ACHIEVEMENTS)
    assert not by_id["goods_explorer"]["hidden"]
    assert by_id["goods_explorer"]["have"] == 1 and by_id["goods_explorer"]["need"] > 1
    assert all(0 <= r["have"] for r in rows) and not any(r["earned"] for r in rows)


def test_a_puzzle_shows_the_own_chains_list(game_env):
    game_env.invest_circularity("repair")
    before = game_env.module.next_up_list()
    game_env.module.on_puzzle_start("first_link")
    with game_env.module.runstate.real_chain():
        assert game_env.module.next_up_list() == before
