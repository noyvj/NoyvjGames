"""I-7: the Desktop Town view's data hook and its wiring (the drawing itself is checked in test_townview_browser.py)."""

import json
from pathlib import Path

from pagefiles import page_text

GAME_DIR = Path(__file__).resolve().parent.parent


def test_the_view_reads_the_region_and_changes_nothing(game_env):
    m = game_env.module
    game_env.invest("housing")
    game_env.advance_round()
    before = json.dumps(m.get_state(), sort_keys=True)
    data = json.loads(m.townview_data())
    assert data["round"] == 2 and data["housing"] == m.region.capacity["housing"]
    assert data["total_arrivals"] == m.region.total_arrivals and data["last_arrivals"] == m.region.arrivals_log[-1]
    assert data["strain"] == m.region.strain_level()
    m.push_townview()  # no page hook in the fake DOM: nothing happens
    assert json.dumps(m.get_state(), sort_keys=True) == before


def test_a_new_region_has_no_arrivals_to_draw(game_env):
    assert json.loads(game_env.module.townview_data())["last_arrivals"] == 0


def test_the_classic_page_keeps_the_simple_visual():
    html = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    assert 'id="townview-toggle-button" class="secondary" type="button" hidden' in html
    assert "src=\"townview.js\"" not in html and "townview.js" in (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    assert 'id="region-visual"' in html


def test_the_view_honours_motion_settings_and_keys():
    js = (GAME_DIR / "townview.js").read_text(encoding="utf-8")
    for needle in ('"reduce-motion"', '"data-lite"', '"data-anim-speed"', "prefers-reduced-motion", "ArrowLeft", '"]"'):
        assert needle in js, needle
    assert "setInterval" not in js and "setTimeout" not in js
    assert "T — open or close the Town view" in page_text("pc.html")
