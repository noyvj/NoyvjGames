"""Z-8: cross-game cameos (shared/cameos.js, shared/unlocks.json). The source game is stood in for by a fake
window.pyodide; the receiving pages are small stand-ins with the same anchors as Lighthouse and Herd."""

import json
from pathlib import Path

from conftest import page_html

ROOT = Path(__file__).resolve().parents[2]
UNLOCKS = json.loads((ROOT / "shared" / "unlocks.json").read_text(encoding="utf-8"))["cameos"]
KEY = "noyvj-cameos-v1"


def page(game, body=""):
    return page_html("", body + '<script src="/shared/cameos.js" data-game-id="%s" defer></script>' % game)


LIGHTHOUSE = page("lighthouse", '<div id="scene-wrap"><svg viewBox="0 0 900 420"><g id="rock-group"></g></svg></div>')
HERD = page("herd", '<div id="pasture-visual" style="position:relative;height:150px"></div>')


def test_every_pair_names_a_real_achievement_and_both_games_load_the_script():
    for cameo in UNLOCKS:
        data = json.loads((ROOT / "games" / cameo["from"]["game"] / "achievements.json").read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data["achievements"]
        assert cameo["from"]["achievement"] in [a["id"] for a in items], cameo
        for game in (cameo["from"]["game"], cameo["to"]):
            for name in ("index.html", "pc.html"):
                html = (ROOT / "games" / game / name).read_text(encoding="utf-8")
                assert 'shared/cameos.js" data-game-id="%s"' % game in html, (game, name)
    assert 'id="rock-group"' in (ROOT / "games/lighthouse/index.html").read_text(encoding="utf-8")
    assert 'id="pasture-visual"' in (ROOT / "games/herd/index.html").read_text(encoding="utf-8")


def test_nothing_appears_until_the_flag_is_set(harness):
    h = harness()
    h.pages["/t.html"] = LIGHTHOUSE
    h.goto()
    h.page.wait_for_timeout(300)
    assert h.page.query_selector("[data-cameo], .noyvj-cameo-note") is None and h.errors == []


def test_the_source_game_sets_only_a_flag(harness):
    h = harness(init_scripts=[
        "window.pyodide = {globals: {get: () => () => ({achievements_earned: ['underway', 'tier_seawalls']})}};"])
    h.pages["/t.html"] = page("tide")
    h.page.clock.install()
    h.goto()
    h.page.wait_for_load_state("networkidle")     # unlocks.json has been read
    h.page.clock.run_for(9000)
    assert json.loads(h.page.evaluate("localStorage.getItem('%s')" % KEY)) == {"found": ["tide-hermit-crab"], "hidden": []}
    assert h.api_calls == [] and h.errors == []


def test_the_receiving_games_draw_it_and_it_can_be_hidden(harness):
    for target, cameo, phone in ((LIGHTHOUSE, "tide-hermit-crab", (360, 740)), (HERD, "canopy-fox", (1440, 900))):
        h = harness(size=phone, init_scripts=[
            "if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1');"
            " localStorage.setItem('%s', JSON.stringify({found: ['%s']})); }" % (KEY, cameo)])
        h.pages["/t.html"] = target
        h.goto()
        h.page.wait_for_selector("[data-cameo='%s']" % cameo)
        assert "from another game" in h.page.get_attribute(".noyvj-cameo-note button", "aria-label")
        assert h.page.eval_on_selector(".noyvj-cameo-note button", "e => e.offsetHeight") >= 44
        h.page.click(".noyvj-cameo-note button")
        assert h.page.query_selector("[data-cameo]") is None
        h.page.reload()
        h.page.wait_for_selector(".noyvj-cameo-note")
        assert h.page.query_selector("[data-cameo]") is None and h.page.inner_text(".noyvj-cameo-note button") == "Show"
        h.page.click(".noyvj-cameo-note button")
        assert h.page.query_selector("[data-cameo]") is not None and h.errors == []


def test_damaged_flags_are_ignored(harness):
    h = harness(init_scripts=["localStorage.setItem('%s', '{\"found\": 5');" % KEY])
    h.pages["/t.html"] = HERD
    h.goto()
    h.page.wait_for_timeout(300)
    assert h.page.query_selector("[data-cameo]") is None and h.errors == []
