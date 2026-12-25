"""R4-PN-23, path stones (champ_mine_path.py)."""


def test_each_finished_quest_lays_one_stone_and_saves(game_env):
    module = game_env.module
    module.show_tool("path")
    for _ in range(2):
        assert module.start_quest() and len(module.path_run.items) == 9
        assert len({pid for _q, pid in module.path_run.items}) == 9
        while module.path_run.active:
            module.render()
            module.path_run.answer(module.path_run.items[module.path_run.index][0]["answer"])
    module.render()
    assert module.path["stones"] == 2 and module.road().startswith("🪨🪨")
    assert module.practice_ledger["pathstones"]["correct"] >= 9
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.path["stones"] == 0
    module.load_state(saved)
    assert module.path["stones"] == 2
