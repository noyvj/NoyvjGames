"""G-9: the scientist view."""

import json
import sys
from pathlib import Path

from .pagefiles import page_text


class _Target:
    def closest(self, selector):
        return self if selector in ('[data-action="scientist-view"]', "[data-action]") else None


class _Event:
    target = _Target()


def _press(game_env):
    game_env.module.on_climate_scientist_click(_Event())


def _open(game_env):
    game_env.module.on_toggle_climate_scientist()
    game_env.module.render()


def test_it_is_off_by_default_and_the_friendly_lines_stay(game_env):
    m = game_env.module
    _open(game_env)
    assert not m.scientist_view
    assert "Scientist view: off" in game_env.elements["climate-scientist-panel"].innerHTML
    assert "scientist-table" not in game_env.elements["climate-scientist-panel"].innerHTML
    assert "[2]" not in game_env.elements["rise-rate-display"].innerText


class _Storage(dict):
    getItem = dict.get

    def setItem(self, key, value):
        self[key] = value


def test_on_it_writes_units_footnotes_and_a_table(game_env, monkeypatch):
    m = game_env.module
    monkeypatch.setattr(sys.modules["js"], "localStorage", _Storage(), raising=False)
    funds = game_env.elements["funds-display"].innerText
    _open(game_env)
    _press(game_env)
    assert m.scientist_view and m.load_scientist_view()
    panel = game_env.elements["climate-scientist-panel"].innerHTML
    assert "scientist-table" in panel and 'data-live="permafrost-carbon"' in panel and "Chosen for play" in panel
    assert panel.count("<li>") == len(m.scientist_footnotes())
    assert "°C per round" in game_env.elements["rise-rate-display"].innerText
    assert "[4]" in game_env.elements["dampening-display"].innerText
    assert game_env.elements["funds-display"].innerText == funds  # other code reads its number
    assert '<th scope="row">D</th>' not in panel  # the worst case stays behind its own reveal button
    _press(game_env)
    assert not m.scientist_view and "[4]" not in game_env.elements["dampening-display"].innerText


def test_the_chosen_unit_is_used(game_env):
    m = game_env.module
    m.set_temp_unit("f")
    m.set_scientist_view(True)
    m.render()
    assert "°F" in game_env.elements["rise-rate-display"].innerText
    m.set_temp_unit("c")


def test_it_is_not_part_of_a_save(game_env):
    m = game_env.module
    m.set_scientist_view(True)
    assert "scientist" not in json.dumps(m.get_state())


def test_no_real_world_figure_is_bundled():
    script = (Path(__file__).resolve().parents[1] / "scientist-view.js").read_text(encoding="utf-8")
    assert "scientist-view.js" in page_text()
    assert "en.wikipedia.org" in script and "1400" not in script and "1,4" not in script
