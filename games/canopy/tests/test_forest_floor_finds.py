"""R4-PC-8: thirty forest floor finds, revealed one at a time by tending fully grown plots."""


def test_the_shelf_fills_in_order_and_stops_at_thirty(game_env):
    m = game_env.module
    assert len(set(m.FOREST_FLOOR_FINDS)) == 30
    assert m.FOREST_FLOOR_FINDS[0] == "Fly agaric" and m.FOREST_FLOOR_FINDS[29] == "Bent billhook"
    assert m.finds_found() == 0
    assert m.reveal_next_find(3) == "Fly agaric" and m.reveal_next_find(3) == "Chanterelle"
    for _ in range(28):
        m.reveal_next_find()
    assert m.finds_found() == 30 and m.reveal_next_find() is None
    game_env.local_storage.setItem(m.FINDS_STORAGE_KEY, "garbage")
    assert m.finds_found() == 0
    game_env.local_storage.setItem(m.FINDS_STORAGE_KEY, '{"found": 99}')
    assert m.finds_found() == 30


def test_only_tending_a_grown_plot_finds_something(game_env):
    m = game_env.module
    m.plots[0].ticks_intact = 5
    assert m.tend_plot(0) is True and m.finds_found() == 0
    for plot in m.plots:
        plot.tend_ticks_left = 0
    m.runstate.tend_cooldown_ticks = 0
    m.plots[1].ticks_intact = 60
    assert m.tend_plot(1) is True and m.finds_found() == 1
    m.render()
    assert game_env.elements["finds-count"].innerText.startswith("1 of 30 finds")
    assert game_env.elements["finds-shelf"].innerHTML == "<li>Fly agaric</li>"
