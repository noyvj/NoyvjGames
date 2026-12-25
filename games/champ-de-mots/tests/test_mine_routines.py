"""R4-PN routines (champ_mine_routines.py)."""


def _finish(run):
    while run.active:
        run.answer(run.items[run.index][0]["answer"])


def test_bedtime_ten_is_the_same_every_night_counts_and_saves(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("bedtime")
    assert module.start_bedtime()
    first = [(q["prompt"], q["choices"], pid) for q, pid in module.bedtime_run.items]
    assert len(first) == 10
    _finish(module.bedtime_run)
    module.render()
    assert module.practice_ledger["bedtime"]["correct"] == 10
    assert state.plots_by_id[first[0][2]].last_watered == state.current_day
    assert module.bedtime["nights"][-1][1] == 10
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert "mine" not in module.get_state() and module.bedtime["ids"] == []
    module.load_state(saved)
    module.start_bedtime()
    assert [(q["prompt"], q["choices"], pid) for q, pid in module.bedtime_run.items] == first


def test_a_broken_bedtime_save_loads_as_empty(game_env):
    module = game_env.module
    for junk in (None, 5, {"bedtime": []}, {"bedtime": {"ids": ["nope"], "nights": [1, [2]]}}):
        module.load_state({"version": 1, "current_day": 0, "plots": {}, "mine": junk})
        assert module.bedtime == {"ids": [], "nights": []}
