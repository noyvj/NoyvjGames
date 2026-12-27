"""shared/next-achievement-auto.js in headless Chromium (planning/TODO.md H-24): the next-up chip with no code in the game.
It reads the rows a game drew in #achievements-list, or the game's Python achievements_summary() when the panel is not
drawn, puts the chip under the toolbar, never names a secret one, can be switched off, and every game page carries it."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import page_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TAG = "next-achievement-auto.js"
# Wired later (their folders were being edited when the chip was added): scripts/wire-shared-includes.py NEXT_UP_LATER.
LATER = {"loop", "tide", "thaw", "grid"}

TOOLBAR = ('<div id="game"><div class="game-toolbar"><button id="achievements-toggle-button" type="button" '
           'onclick="window.__opened = (window.__opened || 0) + 1">Achievements</button></div><p>Board</p></div>')

ROWS = ('<div id="achievements-panel" hidden><ul id="achievements-list">'
        '<li class="earned" data-achievement-id="one"><span class="tick">Earned</span><strong data-achievement-label> One </strong><span>Did one.</span></li>'
        '<li data-achievement-id="secret"><span class="tick">9/10</span><strong data-achievement-label> A mystery </strong><span>Hush.</span></li>'
        '<li data-achievement-id="ten"><span class="tick">3/10</span><strong data-achievement-label> Ten Lit </strong><span>Patch 10 rooms.</span></li>'
        '<li data-achievement-id="of"><span class="tick">1 of 8</span><strong data-achievement-label> Eight </strong><span>Visit 8.</span></li>'
        '<li data-achievement-id="tail"><span class="tick">Not yet</span><strong data-achievement-label> Gates </strong><span>Solve 4 levels. (2/4)</span></li>'
        '<li data-achievement-id="plain"><span class="tick">Not yet</span><strong data-achievement-label> Plain </strong>: Text node only.</li>'
        '</ul></div>')

# A stand-in for Pyodide: runPython answers with what the game's achievements_summary() would give as JSON.
FAKE_PY = """window.__summary = %s;
window.__runs = 0;
window.pyodide = { toPy: function () { return { destroy: function () {} }; },
  runPython: function () { window.__runs += 1; return window.__summary === null ? '' : JSON.stringify(window.__summary); } };"""


def open_page(harness, body, fake=None, init=(), size=(1440, 900), html_attrs=""):
    h = harness(size=size, init_scripts=init)
    script = f"<script>{FAKE_PY % json.dumps(fake)}</script>" if fake is not None else ""
    h.pages["/t.html"] = page_html('<script src="/shared/%s" defer></script>' % TAG, body + script, html_attrs)
    h.goto()
    return h


def chip(h):
    h.page.wait_for_selector("#next-up-chip .noyvj-nextup", state="visible")
    return h.page.evaluate("document.querySelector('#next-up-chip .noyvj-nextup').innerText.replace(/\\s+/g, ' ').trim()")


def test_rows_the_game_drew_are_read_and_the_chip_goes_under_the_toolbar(harness):
    h = open_page(harness, TOOLBAR + ROWS)
    assert chip(h) == "Next up: Gates 2 of 4 Solve 4 levels."
    assert h.page.evaluate("document.querySelector('.game-toolbar').nextElementSibling.id") == "next-up-chip"
    rows = h.page.evaluate("NoyvjNextUpAuto.fromRows()")
    by_id = {r["id"]: r for r in rows}
    assert (by_id["ten"]["have"], by_id["ten"]["need"]) == (3, 10) and (by_id["of"]["have"], by_id["of"]["need"]) == (1, 8)
    assert by_id["secret"]["hidden"] is True and by_id["one"]["earned"] is True
    assert by_id["plain"]["description"] == "Text node only."
    h.page.click("#next-up-chip button")
    assert h.page.evaluate("window.__opened") == 1
    assert h.errors == []


def test_the_chip_follows_the_panel_after_a_click(harness):
    h = open_page(harness, TOOLBAR + ROWS)
    chip(h)
    h.page.evaluate("document.querySelector('[data-achievement-id=ten] .tick').textContent = '9/10'")
    h.page.click("p")
    h.page.wait_for_function("document.querySelector('#next-up-chip .noyvj-nextup').dataset.achievementId === 'ten'")


def test_python_summary_is_used_when_no_rows_are_drawn(harness):
    summary = [{"id": "a", "label": "A", "description": "First.", "earned": True, "progress": None},
               {"id": "b", "label": "B", "description": "Bee.", "earned": False, "progress": [2, 8]},
               {"id": "c", "label": "C", "description": "Sea.", "earned": False, "progress": [41, 100]}]
    h = open_page(harness, TOOLBAR + '<div id="achievements-panel" hidden></div>', fake=summary)
    assert chip(h) == "Next up: C 41 of 100 Sea."
    assert h.errors == []


def test_tiered_summary_like_le_champ_de_mots(harness):
    summary = {"automated": {"earned": [{"id": "a1", "label": "A1"}], "next": {"id": "a5", "label": "Five", "current": 2, "target": 5}},
               "rows": {"earned": [], "next": {"id": "r1", "label": "Row", "current": 0, "target": 3}},
               "hardcore": {"earned": [], "next": None}}
    h = open_page(harness, TOOLBAR, fake=summary)
    assert chip(h) == "Next up: Five 2 of 5"


def test_no_source_means_no_chip_and_no_error(harness):
    h = open_page(harness, TOOLBAR, fake=None)
    h.page.wait_for_timeout(600)
    assert h.page.evaluate("document.querySelectorAll('.noyvj-nextup').length") == 0
    assert h.errors == []


def test_a_page_without_an_achievements_button_is_left_alone(harness):
    h = open_page(harness, ROWS)
    h.page.wait_for_timeout(400)
    assert h.page.evaluate("document.querySelectorAll('#next-up-chip').length") == 0


def test_it_can_be_switched_off(harness):
    h = open_page(harness, TOOLBAR + ROWS, init=("localStorage.setItem('next-up-chip', 'off')",))
    h.page.wait_for_timeout(600)
    assert h.page.evaluate("document.querySelectorAll('.noyvj-nextup').length") == 0


def test_the_desktop_boot_puts_one_short_line_in_the_scene_strip(harness):
    body = TOOLBAR + '<div id="pc-stagebar"></div>' + ROWS
    h = open_page(harness, body, html_attrs='data-layout="pc"')
    chip(h)
    assert h.page.evaluate("document.querySelector('#next-up-chip').parentNode.id") == "pc-stagebar"
    assert h.page.is_hidden("#next-up-chip .noyvj-nextup-desc")


def test_the_desktop_boot_without_a_strip_shows_nothing(harness):
    h = open_page(harness, TOOLBAR + ROWS, html_attrs='data-layout="pc"')
    h.page.wait_for_timeout(600)
    assert h.page.evaluate("document.querySelectorAll('#next-up-chip').length") == 0


def test_it_fits_a_360px_screen(harness):
    h = open_page(harness, TOOLBAR + ROWS, size=(360, 740))
    chip(h)
    assert h.page.evaluate("document.documentElement.scrollWidth") <= 360


def test_every_game_with_achievements_carries_the_tag():
    missing = []
    for folder in sorted((ROOT / "games").iterdir()):
        page = folder / "index.html"
        if not page.is_file() or not (folder / "achievements.json").is_file():
            continue
        has = TAG in page.read_text(encoding="utf-8")
        if folder.name in LATER:
            continue
        if not has:
            missing.append(folder.name)
    assert missing == []


def test_the_settings_page_switch(harness):
    h = harness(size=(360, 740))
    h.pages["/settings.html"] = (ROOT / "settings.html").read_text(encoding="utf-8")
    h.goto("/settings.html")
    box = "#settings-nextup"
    assert h.page.is_checked(box)
    h.page.click(box)
    assert h.page.evaluate("localStorage.getItem('next-up-chip')") == "off"
    h.page.click(box)
    assert h.page.evaluate("localStorage.getItem('next-up-chip')") is None
    assert h.page.evaluate("document.documentElement.scrollWidth") <= 360


def test_the_chip_arrives_with_the_engine_not_seconds_after(harness):
    """A late chip pushes the board down under a finger (phones), so it is drawn as soon as the game can be read."""
    h = open_page(harness, TOOLBAR + '<div id="achievements-panel" hidden></div><p>Board</p>', size=(360, 740))
    h.page.wait_for_timeout(1200)   # the engine is still loading: nothing to show yet
    h.page.evaluate(FAKE_PY % json.dumps([{"id": "b", "label": "B", "description": "Bee.", "earned": False, "progress": [2, 8]}]))
    h.page.wait_for_selector("#next-up-chip .noyvj-nextup", state="visible", timeout=700)
    assert h.errors == []
