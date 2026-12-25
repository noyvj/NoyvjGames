"""R4-CA-6: the paint tool applies Clear, Replant or Adopt to one plot per stroke."""


def test_painting_clears_replants_and_adopts(game_env):
    m = game_env.module
    game_env.tick(3)
    assert m.paint_plot("clear", 0) is True and m.paint_plot("clear", 1) is True
    assert m.paint_plot("clear", 0) is False  # already bare
    assert m.total_income > 0 and m.plots[1].state == m.BARE
    assert m.paint_plot("replant", 0) is True and m.plots[0].state == m.REPLANTING
    assert m.paint_plot("adopt", 5) is True and m.adopted_plot_index == 5
    assert m.paint_plot("adopt", 5) is False


def test_bad_strokes_do_nothing(game_env):
    m = game_env.module
    assert m.paint_plot("burn", 0) is False and m.paint_plot("clear", 99) is False and m.paint_plot("clear", "1") is False
    assert all(p.state == m.PRESERVED for p in m.plots)
