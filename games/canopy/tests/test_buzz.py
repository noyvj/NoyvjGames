"""R4-CAMO-3: a replant or a caught golden seedling asks the page for a buzz; the page decides (off by default)."""
import sys
import types


def _count_buzzes():
    calls = []
    sys.modules["js"].window = types.SimpleNamespace(canopyBuzz=lambda: calls.append(1))
    return calls


def test_replant_and_golden_seedling_buzz_once_each(game_env):
    module = game_env.module
    calls = _count_buzzes()
    module.plots[0].state = "bare"
    module.select_plot(0)
    module.on_replant()
    assert len(calls) == 1
    module.plots[1].state = "bare"
    module.golden_seedling = {"plot": 1, "ticks_left": 5}
    assert module.collect_golden_seedling(1)
    assert len(calls) == 2


def test_nothing_happens_without_the_hook_or_when_nothing_was_replanted(game_env):
    module = game_env.module
    module.select_plot(0)  # a standing plot: Replant does nothing
    calls = _count_buzzes()
    module.on_replant()
    assert calls == []
    sys.modules["js"].window = types.SimpleNamespace()
    module._buzz()  # no hook, no error
