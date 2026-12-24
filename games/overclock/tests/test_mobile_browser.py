"""A 320px phone: nothing spills sideways (with the widest ring and every panel open), the buttons are big enough to press and every one has a name."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright

PANELS = ("tree", "collection", "achievements", "changelog", "settings", "info-page")
OVERFLOW = "document.documentElement.scrollWidth - window.innerWidth"
UNNAMED = """() => [...document.querySelectorAll('#game button, #action-main button')].filter(b => b.getClientRects().length)
    .filter(b => !(b.getAttribute('aria-label') || b.textContent).trim()).map(b => b.id || b.className)"""
SMALL = """() => [...document.querySelectorAll('#game button, #action-main button')].filter(b => b.getClientRects().length)
    .filter(b => b.getBoundingClientRect().height < 43.5).map(b => b.id || b.textContent)"""


def test_the_widest_ship_and_every_panel_fit(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        try:
            page.evaluate("""() => { const h = window.pyodide.globals.get('handle');
                window.pyodide.runPython("GAME.progress.medals = {s['id']: ['clear','quick','cool'] for s in CONTENT.sector_rows}");
                for (const n of ['presets','skiff','heron']) h(JSON.stringify({action:'buy', node:n}));
                h(JSON.stringify({action:'ship', ship:'heron'})); window.overclockRefresh(); }""")
            page.click('[data-sector="s01"]')
            assert page.locator("#ring .slot").count() == 8
            assert page.evaluate(OVERFLOW) <= 0
            for name in PANELS:
                page.click("#%s-toggle-button" % name)
                assert page.is_visible("#%s-panel" % name)
                assert page.evaluate(OVERFLOW) <= 0, name
                assert page.evaluate(UNNAMED) == [], name
                assert page.evaluate(SMALL) == [], name
                page.click("#%s-toggle-button" % name)
            page.click("#engage-button")
            boxes = [page.locator('#ring [data-slot="%d"]' % i).bounding_box() for i in range(8)]
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    apart = a["x"] + a["width"] <= b["x"] + 1 or b["x"] + b["width"] <= a["x"] + 1 or \
                        a["y"] + a["height"] <= b["y"] + 1 or b["y"] + b["height"] <= a["y"] + 1
                    assert apart, ("slots overlap", a, b)
            assert page.evaluate("document.body.contains(document.querySelector('#action-main.mobile-docked'))")
            assert page.evaluate(OVERFLOW) <= 0
            page.click("#fire-button")
            page.wait_for_function("document.querySelector('#announce').textContent.includes('fires')")
            assert page.page_errors == []
        finally:
            browser.close()
