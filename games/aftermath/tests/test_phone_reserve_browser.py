"""On a phone the cards above the toolbar arrive by download after the game has started. Their room is kept from the start,
so the toolbar must not move when they land."""

import pytest

pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("size", [(360, 740), (390, 844)])
def test_the_toolbar_stays_put_when_the_phone_cards_arrive(base, size):
    from playwright.sync_api import sync_playwright
    top = "(() => { const r = document.querySelector('.game-toolbar').getBoundingClientRect(); return r.top + scrollY; })()"
    held = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": size[0], "height": size[1]}, service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        context.route("**/view-phone.js", lambda route: held.append(route))   # the download is slow
        page = context.new_page()
        page.goto(base + "index.html#play")
        page.wait_for_function("document.querySelector('#view-top') && window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_timeout(1500)
        before = page.evaluate(top)
        assert held
        for route in held:
            route.continue_()
        page.wait_for_selector("#view-home", state="attached", timeout=30000)
        page.wait_for_timeout(500)
        assert abs(page.evaluate(top) - before) <= 8
        browser.close()
