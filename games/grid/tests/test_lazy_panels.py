"""C-30: closed panels are built when opened, not on every redraw; the page says when the engine is still loading."""
from .pagefiles import page_text

LAZY = (("plan-table", "plan-body"), ("fleet-overview", "fleet-body"), ("schematic-panel", "schematic-graphic"),
        ("capacity-factor-panel", "capacity-factor-table"))


def _empty(element):
    return not element.innerHTML and not element.children


def _clear(element):
    element.innerHTML = ""


def test_closed_panels_are_skipped_and_built_when_opened(game_env):
    g = game_env.module
    for panel_id, body_id in LAZY:
        panel, body = game_env.elements[panel_id], game_env.elements[body_id]
        panel.open = False
        _clear(body)
        g.render()
        assert _empty(body), panel_id
        panel.dispatch("toggle", None)  # a closing toggle builds nothing
        assert _empty(body), panel_id
        panel.open = True
        panel.dispatch("toggle", None)
        assert not _empty(body), panel_id


def test_boot_shows_a_loading_state_until_the_engine_is_ready(game_env):
    boot = page_text("index.html")
    assert "showEngineLoading" in boot and "Loading the game engine" in boot
    assert boot.index("loading.done()") < boot.index("await pyodide.runPythonAsync(code)")
