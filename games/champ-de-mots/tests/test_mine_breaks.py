"""R4-PN time away (champ_mine_breaks.py)."""


def test_a_break_offers_a_walk_that_wakes_every_plot(game_env, monkeypatch):
    module, state = game_env.module, game_env.state
    calendar = __import__("champ_calendar")
    monkeypatch.setattr(calendar, "_today_override", "2026-03-01")
    for plot in state.plots[:12]:
        state.review(plot.plot_id, True)
    module.note_study_answer()
    state.advance_day(9)
    stages = [p.stage for p in state.plots[:12]]
    module.render()
    assert not module.rescue_offered()
    monkeypatch.setattr(calendar, "_today_override", "2026-03-08")
    module.render()
    assert module.days_away() == 7 and module.rescue_offered()
    assert "plot--resting" in module.plot_cells[state.plots[0].plot_id].className
    assert "rescue-open-button" in game_env.elements
    module.show_tool("rescue")
    assert module.start_walk() and len(module.rescue_run.items) == 10
    while module.rescue_run.active:
        module.rescue_run.answer(module.rescue_run.items[module.rescue_run.index][0]["answer"])
    module.render()
    assert not any(module.is_wilting(p, state.current_day) for p in state.plots)
    assert "plot--resting" not in module.plot_cells[state.plots[11].plot_id].className
    assert all(p.stage != "seed" for p in state.plots[:12]) and len(stages) == 12
    assert module.practice_ledger["rescue"]["correct"] == 10
    saved = module.get_state()
    assert saved["mine"]["rescue"] == {"done": "2026-03-08"}
    module.load_state(saved)
    assert not module.rescue_offered()


def test_fog_settles_on_old_plots_and_lifts_when_watered(game_env, monkeypatch):
    module, state = game_env.module, game_env.state
    store = {}
    breaks = __import__("champ_mine_breaks")
    monkeypatch.setattr(breaks, "pref_get", lambda key, default=None: store.get(key, default))
    monkeypatch.setattr(breaks, "pref_set", lambda key, value: store.__setitem__(key, str(value)))
    plot = state.plots[0]
    state.review(plot.plot_id, True)
    state.advance_day(4)
    module.render()
    assert "plot--fog" not in module.plot_cells[plot.plot_id].className
    store[breaks.PREF_FOG] = "1"
    module.render()
    assert "plot--fog" in module.plot_cells[plot.plot_id].className
    module.water_plot(plot)
    module.render()
    assert "plot--fog" not in module.plot_cells[plot.plot_id].className
