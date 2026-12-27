"""R4-CAMO-3 to 9 on a real phone-width page: buzz setting, resume, thumb arc, summary card, night forest, poacher
banner and the tab strip."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from phone_helpers import open_phone  # noqa: E402


def test_buzz_setting_is_off_until_ticked(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#settings-toggle-button")
        assert page.is_checked("#buzz-checkbox") is False
        page.check("#buzz-checkbox")
        assert page.evaluate("localStorage.getItem('canopy-buzz')") == "true"
        page.click("#settings-reset-button")
        assert page.is_checked("#buzz-checkbox") is False
        assert page.page_errors == []
        browser.close()


def test_the_last_plot_and_its_sheet_come_back_after_a_reload(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#plot-14", force=True)
        page.dispatch_event("#plot-14", "contextmenu")
        page.wait_for_selector("#plot-sheet:not([hidden])")
        page.reload()
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_selector("#plot-14.plot-selected")
        assert page.is_visible("#plot-sheet")
        page.click("#plot-sheet-close")
        assert page.page_errors == []
        browser.close()


def test_the_thumb_arc_presses_the_real_buttons_and_swaps_sides(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.eval_on_selector("#plot-grid", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_selector("#thumb-arc:not([hidden])")
        assert page.is_disabled("#arc-golden") and page.is_disabled("#arc-replant")
        page.click("#plot-8", force=True)
        page.click("#arc-tend")
        page.wait_for_selector("#plot-8.plot-tended")
        right = page.eval_on_selector("#arc-tend", "e => e.getBoundingClientRect().right")
        page.click("#arc-swap")
        assert page.eval_on_selector("#arc-tend", "e => e.getBoundingClientRect().right") < right
        assert page.evaluate("localStorage.getItem('canopy-arc-side')") == "left"
        for button in ("#arc-tend", "#arc-golden", "#arc-replant", "#arc-swap"):
            box = page.eval_on_selector(button, "e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.width]; }")
            assert box[0] >= 0 and box[1] <= 320 and box[2] >= 44
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


STANDALONE = """
  const real = window.matchMedia.bind(window);
  window.matchMedia = (q) => q.includes('display-mode') ? { matches: true, addEventListener() {} } : real(q);
  localStorage.setItem('canopy-summary-v1', JSON.stringify({standing: 123.45, upright: 30, plots: 36,
    contract: 'Replant 3 plots'}));
"""


def test_the_installed_app_shows_the_summary_card_at_once_and_a_tab_does_not(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 640}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        ctx.route("**/cdn.jsdelivr.net/**", lambda route: route.abort())  # the card must not need the engine
        ctx.add_init_script(STANDALONE)
        page = ctx.new_page()
        page.goto(base + "index.html#play")
        page.wait_for_selector("#summary-card")
        text = page.inner_text("#summary-card")
        assert "123.5" in text or "123.4" in text
        assert "30 of 36 plots standing" in text and "Replant 3 plots" in text
        page.keyboard.press("Escape")
        assert page.query_selector("#summary-card") is None
        browser.close()
        browser, page = open_phone(p, base)
        assert page.query_selector("#summary-card") is None
        assert '"plots": 36' in page.evaluate("window.pyodide.globals.get('summary_card_json')()")
        browser.close()


def test_the_night_forest_shows_one_number_and_leaves_on_escape(base):
    import re
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.click("#night-forest-button")
        page.wait_for_selector("#night-forest .night-value:not(:empty)")
        text = page.inner_text("#night-forest")
        assert len(re.findall(r"\d[\d.,k]*", text)) == 1, text
        page.keyboard.press("Escape")
        assert page.query_selector("#night-forest") is None
        assert page.evaluate("document.activeElement.id") == "night-forest-button"
        page.click("#night-forest-button")
        # Nothing with numbers (the sticky bar, the save pill) may show over the night view.
        assert page.evaluate("document.getElementById('night-forest').contains(document.elementFromPoint(30, 10))")
        assert page.page_errors == []
        browser.close()


def _poacher_level(page):
    page.evaluate("window.pyodide.globals.get('start_level')('poacher_patrol', true)")
    page.wait_for_selector("#poacher-banner:not([hidden])", timeout=60000)


def test_the_poacher_banner_drives_off_with_a_tap_and_swipes_away(base):
    from phone_helpers import touch
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        _poacher_level(page)
        assert "Poacher at" in page.inner_text("#poacher-drive")
        assert page.eval_on_selector("#poacher-drive", "e => e.getBoundingClientRect().height") >= 56
        page.click("#poacher-drive")
        page.wait_for_selector("#poacher-banner", state="hidden")
        page.wait_for_selector("#poacher-banner:not([hidden])", timeout=40000)
        x, y = page.eval_on_selector("#poacher-drive", "e => { const r = e.getBoundingClientRect(); return [r.x + 20, r.y + 20]; }")
        touch(page, [[(x, y)], [(x + 60, y)], [(x + 150, y)]])
        assert page.is_hidden("#poacher-banner")
        assert page.query_selector(".plot-poacher"), "swiping away must not drive the poacher off"
        assert page.page_errors == []
        browser.close()


def test_the_tab_strip_shows_one_card_and_a_flick_moves_along(base):
    from phone_helpers import touch
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.wait_for_selector("#tab-strip")
        page.click("#tab-contracts")
        page.wait_for_selector("#contracts-panel:not([hidden])")
        assert page.is_hidden("#plot-grid") and page.is_hidden("#action-panel")
        assert page.get_attribute("#tab-contracts", "aria-current") == "page"
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        x, y = page.eval_on_selector("#game h1", "e => { const r = e.getBoundingClientRect(); return [r.x, r.y + r.height / 2]; }")
        touch(page, [[(x + 220, y)], [(x + 120, y)], [(x + 40, y)]])
        page.wait_for_selector("#vault-panel:not([hidden])")
        assert page.is_hidden("#contracts-panel")
        page.click("#tab-almanac")
        page.wait_for_selector("#almanac-panel:not([hidden])")
        page.keyboard.press("Escape")
        page.wait_for_selector("#plot-grid", state="visible")
        assert page.get_attribute("#tab-plots", "aria-current") == "page"
        page.click("#tab-contracts")
        page.click("#tab-plots")
        assert page.is_hidden("#contracts-panel") and page.is_visible("#action-panel")
        assert page.page_errors == []
        browser.close()


def test_the_folded_dock_leaves_the_forest_room(base):
    """Paint and Tree ages sit behind "..." until used, so the folded dock does not take a third of a phone screen."""
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.wait_for_selector("#paint-bar", state="attached")
        page.wait_for_selector("#age-toggle", state="attached")
        dock = "document.querySelector('#action-panel').getBoundingClientRect().height"
        assert page.evaluate(dock) <= 180
        assert not page.is_visible("#paint-bar") and not page.is_visible("#age-toggle")
        page.click("#action-dock-more")
        assert page.is_visible("#paint-bar") and page.is_visible("#age-toggle")
        page.click("#paint-clear")
        page.click("#action-dock-more")
        assert page.is_visible("#paint-off")  # an active tool stays in view so it can be turned off
        page.click("#paint-off")
        assert not page.is_visible("#paint-bar")
        assert page.page_errors == []
        browser.close()


def test_the_plot_sheet_is_on_screen_and_on_top(base):
    """#game has a backdrop-filter, which used to pin the fixed sheet to the bottom of the box, far off screen."""
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#plot-14", force=True)
        page.dispatch_event("#plot-14", "contextmenu")
        page.wait_for_selector("#plot-sheet:not([hidden])")
        covered = page.evaluate("""['plot-sheet-clear','plot-sheet-replant','plot-sheet-adopt','plot-sheet-close'].filter(id => {
            const b = document.getElementById(id), r = b.getBoundingClientRect();
            const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !(top === b || b.contains(top));
        })""")
        assert covered == []
        page.click("#plot-sheet-close")
        assert page.is_hidden("#plot-sheet")
        assert page.page_errors == []
        browser.close()
