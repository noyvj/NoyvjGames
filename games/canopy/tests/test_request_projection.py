"""R4-CA-7: each request shows what accepting it does to the forest's value over ten seasons."""


def _ask(m, kind="clear", plot=0, reason="housing"):
    m.pending_stakeholder_request = {"plot_index": plot, "reason": reason, "kind": kind}


def test_a_clear_request_shows_a_loss_and_the_income(game_env):
    m = game_env.module
    game_env.tick(5)
    _ask(m)
    before = dict(m.plots[0].__dict__)
    text = m.request_projection_text()
    assert "standing value by about -" in text and "over 10 seasons" in text and "income now" in text
    assert m.plots[0].__dict__ == before  # only a copy was stepped
    m.render()
    assert game_env.elements["stakeholder-projection"].innerText == text


def test_gifts_show_a_gain(game_env):
    m = game_env.module
    _ask(m, "incentive", reason="ecotourism")
    assert "no standing value" in m.request_projection_text()
    m.plots[0].clear()
    _ask(m, "replant_grant")
    assert "by about +" in m.request_projection_text() and m.plots[0].state == m.BARE
    m.pending_stakeholder_request = None
    assert m.request_projection_text() == ""
