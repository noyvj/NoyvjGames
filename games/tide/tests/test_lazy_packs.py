"""LZ-4: the puzzle shed, two harbour views and the phone layout are lazy packs (modules.json), fetched only when
they are first needed. The browser tests drive the real page."""

import json
import re
import sys

import pytest
from browser_helpers import open_game

from .conftest import GAME_DIR

PACKS = json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]
PUZZLE_PANELS = ["bench", "acid", "drain", "salvage", "saboteur", "lens", "flags", "gears", "mystery", "charts"]


def test_every_pack_is_listed_with_about_its_real_size():
    for pack in PACKS:
        size = (GAME_DIR / pack["url"]).stat().st_size
        assert size / 2 <= pack["bytes"] <= size * 2, pack["id"]


def test_neither_page_loads_a_pack_at_boot_and_both_have_the_loader():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert re.search(r'lazy-packs\.js" data-game-id="tide" data-manifest="modules\.json"', html), page
        for pack in PACKS:
            assert f'src="{pack["url"]}"' not in html, f"{page} loads {pack['url']} at boot"


def test_the_boot_script_asks_only_for_packs_the_manifest_has():
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    wanted = re.findall(r'"((?:puzzle|view|shelf)-[a-z0-9]+)"', boot)
    assert sorted(wanted) == sorted(p["id"] for p in PACKS if p["kind"] in ("python", "json"))


def test_joining_a_pack_twice_or_an_unknown_name_is_harmless(game_env):
    game = game_env.module
    parts = len(game._PARTS)
    assert game.adopt_part("tide_lens") is True
    assert game.adopt_part("tide_lens") is True
    assert game.adopt_part("tide_rules") is False and game.adopt_part("nothing") is False
    assert len(game._PARTS) == parts


def test_a_pack_that_is_not_there_is_refused_without_an_error(game_env, monkeypatch):
    game = game_env.module
    game._PARTS.remove(sys.modules["tide_lens"])
    monkeypatch.setitem(sys.modules, "tide_lens", None)  # importing it now raises ModuleNotFoundError
    assert game.adopt_part("tide_lens") is False


def test_the_jar_ids_in_the_code_are_the_ones_in_the_facts_file(game_env):
    game = game_env.module
    assert list(game.JAR_KEYS) == [game.jar_key(entry) for entry in game.specimens()["specimens"]]


def test_jars_are_collected_before_the_facts_file_is_here(game_env, monkeypatch):
    game = game_env.module
    monkeypatch.setattr(game, "load_specimens", lambda: {"read": "", "specimens": []})
    monkeypatch.setattr(game, "_data", None)
    game.state.season = 3
    game.collect_jars(game.state)
    assert game.JAR_KEYS[1] in game.keep_ids("jars")
    assert "not here yet" in game.jars_body(game.state)


# ---- in the browser ---------------------------------------------------------------------------------------------------

sync_api = pytest.importorskip("playwright.sync_api")

GET_STATE = "JSON.parse(window.pyodide.runPython('import json\\njson.dumps(get_state())'))"


def _requests(page):
    seen = []
    page.on("request", lambda request: seen.append(request.url.rsplit("/", 1)[-1]))
    return seen


def _panels(page, group):
    return page.evaluate(
        f"Array.from(document.querySelectorAll('#harbour-group-{group} > details')).map(d => d.id.slice(3))")


def _wait_group(page, group):
    page.wait_for_function(f"document.querySelector('#harbour-group-{group}').dataset.loaded === 'true'", timeout=60000)


def test_the_puzzles_load_when_the_shed_is_first_opened_and_an_old_save_is_unchanged(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 900)
        seen = _requests(page)
        assert _panels(page, "puzzles") == []
        assert page.evaluate("window.pyodide.FS.analyzePath('tide_lens.py').exists") is False
        # A save made by someone who solved puzzles loads and saves the same before their code is here.
        page.evaluate("""(() => { const data = %s;
            data.harbour = Object.assign(data.harbour || {}, {acid_boost: true, drain_boost: true});
            data.keep = {lens: ['0', '1'], gears: ['0'], salvage: ['Boot']};
            const load = window.pyodide.globals.get('load_state');
            load(window.pyodide.toPy(data)); })()""" % GET_STATE)
        before = page.evaluate(GET_STATE)
        assert before["harbour"]["acid_boost"] is True and before["keep"]["lens"] == ["0", "1"]
        page.click("#harbour-group-puzzles > summary")
        _wait_group(page, "puzzles")
        assert _panels(page, "puzzles") == PUZZLE_PANELS
        assert page.evaluate("document.querySelector('#harbour-group-puzzles').open")
        assert page.evaluate("document.querySelector('#hb-lens-body').textContent.includes('Lenses aimed: 2 of')")
        assert page.evaluate(GET_STATE) == before
        # Closing and opening again fetches nothing and adds nothing.
        fetched = len([name for name in seen if name.startswith("tide_")])
        page.click("#harbour-group-puzzles > summary")
        page.click("#harbour-group-puzzles > summary")
        page.wait_for_timeout(200)
        assert len([name for name in seen if name.startswith("tide_")]) == fetched == 8
        assert _panels(page, "puzzles") == PUZZLE_PANELS
        assert "shelf" not in " ".join(seen) and "specimens.json" not in seen
        page.click("#harbour-group-shelves > summary")
        _wait_group(page, "shelves")
        assert "specimens.json" in seen
        page.wait_for_function("document.querySelector('#hb-jars-body').textContent.includes('of 24 jars filled')")
        page.click("#harbour-group-views > summary")
        _wait_group(page, "views")
        assert _panels(page, "views")[-2:] == ["cutaway", "coast3d"]
        page.wait_for_selector("#hb-coast3d-body canvas", state="attached", timeout=20000)
        assert not page.page_errors
        browser.close()


def test_a_missing_pack_leaves_the_game_working_and_can_be_tried_again(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 900)
        blocked = {"on": True}
        page.context.route("**/games/tide/tide_lens.py*",
                           lambda route: route.abort() if blocked["on"] else route.fallback())
        page.click("#harbour-group-puzzles > summary")
        page.wait_for_selector(".noyvj-pack-retry", timeout=60000)
        others = [sid for sid in PUZZLE_PANELS if sid != "lens"]
        page.wait_for_function("document.querySelectorAll('#harbour-group-puzzles > details').length === %d" % len(others))
        assert _panels(page, "puzzles") == others  # the rest of the shed is there
        season = page.inner_text("#season-display")
        page.click("#advance-season-button")
        assert page.inner_text("#season-display") != season
        blocked["on"] = False
        page.click(".noyvj-pack-retry")
        _wait_group(page, "puzzles")
        assert _panels(page, "puzzles") == PUZZLE_PANELS  # back in its usual place
        assert not page.page_errors
        browser.close()


def test_the_phone_layout_is_only_fetched_on_a_phone_sized_screen(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 900)
        assert page.evaluate("!document.getElementById('tide-strip')")
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_selector("#tide-strip", state="attached", timeout=20000)
        page.wait_for_function("document.documentElement.classList.contains('tide-phone')")
        assert not page.page_errors
        browser.close()
