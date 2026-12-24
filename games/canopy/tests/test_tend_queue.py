"""R4-CAMO-2 and R4-CAMO-10: the Tend queue keeps Tend's one-plot-at-a-time rule and only starts the next one."""


def _finish_tend(game_env):
    for _ in range(25):
        game_env.module.tick()


def test_queue_tends_one_plot_at_a_time_in_order(game_env):
    module = game_env.module
    assert module.queue_tend("0,1,2") == 3
    assert module.plots[0].tend_ticks_left > 0
    assert module.plots[1].tend_ticks_left == 0
    assert module.tend_queue_length() == 2
    _finish_tend(game_env)
    assert module.plots[1].tend_ticks_left > 0 or module.tends_done >= 2
    assert module.tend_queue_length() == 1


def test_bare_repeated_and_unknown_plots_are_not_queued(game_env):
    module = game_env.module
    module.plots[1].state = "bare"
    assert module.queue_tend([0, 1, 2, 2, 999]) == 2
    assert module.tend_queue_length() == 1


def test_row_queue_and_stopping_it(game_env):
    module = game_env.module
    module.select_plot(8)
    assert module.queue_tend_row() == 6
    assert module.clear_tend_queue() == 5
    assert module.tend_queue_length() == 0
    assert module.plots[6].tend_ticks_left > 0, "the Tend already running carries on"


def test_a_reset_empties_the_queue_and_it_is_never_saved(game_env):
    module = game_env.module
    module.queue_tend("0,1,2")
    assert "tend_queue" not in module.get_state()
    module.reset_session()
    assert module.tend_queue_length() == 0


def test_tend_all_puts_recovering_plots_first_and_names_the_bare_ones(game_env):
    module = game_env.module
    module.plots[0].state = "bare"
    module.plots[5].state = "replanting"
    module.plots[5].replant_ticks_remaining = 30
    text = module.queue_tend_all()
    assert "Queued Tend for 35 plots" in text and "1 bare plot skipped" in text
    assert module.plots[5].tend_ticks_left > 0
    assert "Nothing new" in module.queue_tend_all()
