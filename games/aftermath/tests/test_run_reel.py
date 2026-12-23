"""GE-29: the run recap highlight reel (worst hit and best save), with a skip button and a static fallback."""

from .pagefiles import game_css


def _finished(game_env, invest=0):
    m = game_env.module
    for _ in range(invest):
        game_env.invest_resilience()
    for _ in range(7):
        game_env.resolve_event()
    return m.run


def _reel(game_env):
    panel = game_env.elements["run-summary-panel"]
    return next((c for c in panel.children if getattr(c, "id", None) == "run-reel"), None)


def test_worst_hit_and_best_save_are_picked_from_the_event_log(game_env):
    m = game_env.module
    log = [
        {"type": "flood", "damage": 20.0, "severity": 1.0},      # prevented 20
        {"type": "storm", "damage": 45.0, "severity": 1.0},      # prevented 5  (the worst hit)
        {"type": "heatwave", "damage": 5.0, "severity": 1.0},    # prevented 30 (the best save)
    ]
    assert m.worst_hit_index(log) == 1 and m.best_save_index(log) == 2
    cards = m.reel_cards(log)
    assert [k for k, _t in cards] == ["worst", "best"]
    assert cards[0][1].startswith("\U0001F4A5 Worst hit: ") and "Storm (event 2), 45 damage, 10% prevented." in cards[0][1]
    assert "Heatwave (event 3), prevented 30 damage, took 5, 86% prevented." in cards[1][1]
    assert m.reel_cards([]) == [] and m.worst_hit_index([]) is None and m.best_save_index([]) is None


def test_ties_take_the_first_event(game_env):
    m = game_env.module
    log = [{"type": "flood", "damage": 10.0, "severity": 1.0}, {"type": "flood", "damage": 10.0, "severity": 1.0}]
    assert m.worst_hit_index(log) == 0 and m.best_save_index(log) == 0


def test_the_reel_appears_above_the_event_lines_when_a_run_ends(game_env):
    run = _finished(game_env, invest=2)
    panel = game_env.elements["run-summary-panel"]
    assert panel.hidden is False
    reel = _reel(game_env)
    assert reel is not None and reel.getAttribute("aria-label") == "Run highlights"
    index = panel.children.index(reel)
    assert panel.children[index - 1].className == "run-summary-stats"
    assert panel.children[index + 1].className.startswith("past-run-event")  # the table comes after it
    texts = [c.innerText for c in reel.children if c.className.startswith("run-reel-card")]
    worst = max(run.event_log, key=lambda e: e["damage"])
    assert f"{worst['damage']:.0f} damage" in texts[0] and len(texts) == 2


def test_no_reel_while_the_run_is_under_way(game_env):
    game_env.resolve_event()
    assert game_env.elements["run-summary-panel"].hidden is True
    assert _reel(game_env) is None


def test_with_effects_on_it_animates_and_offers_a_skip_button(game_env):
    _finished(game_env)
    reel = _reel(game_env)
    assert "run-reel--animated" in reel.className
    skip = next(c for c in reel.children if getattr(c, "id", "") == "run-reel-skip")
    assert skip.innerText == "Skip highlights" and skip.getAttribute("type") == "button"
    delays = [c.style.animationDelay for c in reel.children if c.className.startswith("run-reel-card")]
    assert delays[0].endswith("s") and float(delays[1][:-1]) > float(delays[0][:-1])


def test_the_skip_button_shows_both_cards_at_rest(game_env):
    m = game_env.module
    _finished(game_env)
    skip = next(c for c in _reel(game_env).children if getattr(c, "id", "") == "run-reel-skip")

    class Click:
        target = skip

    game_env.elements["run-summary-panel"].dispatch("click", Click)
    reel = _reel(game_env)
    assert "run-reel--animated" not in reel.className
    assert not any(getattr(c, "id", "") == "run-reel-skip" for c in reel.children)
    assert m.runstate.reel_skipped == game_env.run.run_number


def test_a_click_that_is_not_the_skip_button_does_nothing(game_env):
    m = game_env.module
    _finished(game_env)

    class Click:
        target = game_env.elements["run-summary-panel"]
    game_env.elements["run-summary-panel"].dispatch("click", Click)
    assert m.runstate.reel_skipped is None
    assert "run-reel--animated" in _reel(game_env).className


def test_reduced_motion_and_the_effects_switch_give_a_static_reel_with_no_skip_button(game_env):
    for key in ("aftermath-reduced-motion", "aftermath-effects"):
        game_env.local_storage.setItem(key, "true" if "motion" in key else "false")
        game_env.module.runstate.reel_started = None
        game_env.module.runstate.reel_skipped = None
        _finished(game_env) if not game_env.run.is_complete() else game_env.module.render()
        reel = _reel(game_env)
        assert "run-reel--animated" not in reel.className, key
        assert not any(getattr(c, "id", "") == "run-reel-skip" for c in reel.children), key
        assert len([c for c in reel.children if c.className.startswith("run-reel-card")]) == 2
        game_env.local_storage.removeItem(key)


def test_it_plays_once_per_run_later_renders_show_it_at_rest(game_env, monkeypatch):
    m = game_env.module
    clock = {"t": 1000.0}
    monkeypatch.setattr(m, "_now", lambda: clock["t"])
    _finished(game_env)
    assert "run-reel--animated" in _reel(game_env).className
    clock["t"] += 2.0
    m.render()
    reel = _reel(game_env)  # two seconds in: it carries on from there, the first card's delay is already behind it
    assert "run-reel--animated" in reel.className
    first = next(c for c in reel.children if c.className.startswith("run-reel-card"))
    assert first.style.animationDelay == "-2.00s"
    clock["t"] += 4.0
    m.render()
    assert "run-reel--animated" not in _reel(game_env).className  # past five seconds: at rest for good


def test_a_new_run_gets_its_own_reel(game_env, monkeypatch):
    m = game_env.module
    clock = {"t": 50.0}
    monkeypatch.setattr(m, "_now", lambda: clock["t"])
    _finished(game_env)
    clock["t"] += 30.0
    game_env.start_new_run()
    for _ in range(7):
        game_env.resolve_event()
    assert "run-reel--animated" in _reel(game_env).className
    assert m.runstate.reel_started[0] == game_env.run.run_number


def test_the_stylesheet_hides_nothing_when_motion_is_off():
    css = game_css()
    assert ".run-reel--animated .run-reel-card { opacity: 0;" in css
    assert 'html[data-reduced-motion="true"] .run-reel--animated .run-reel-card' in css
    assert "@media (prefers-reduced-motion: reduce)" in css and ".run-reel-skip { width: auto; align-self: flex-start; min-height: 44px;" in css
