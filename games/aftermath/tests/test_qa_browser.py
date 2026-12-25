"""QA-2: layout faults found by playing the game in a browser."""

import re

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

QUIET = "try { localStorage.setItem('tutorial-seen:aftermath', 'true'); } catch (e) {}"


@pytest.fixture(scope="module")
def chromium():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def _open(chromium, base, page_name, width, height):
    ctx = chromium.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route(re.compile(r"^https?://(?!localhost|cdn\.jsdelivr\.net).*"), lambda route: route.abort())
    ctx.add_init_script(QUIET)
    page = ctx.new_page()
    page.goto(base + page_name + "#play", wait_until="domcontentloaded", timeout=180000)
    page.wait_for_function("!!(window.pyodide && window.pyodide.globals.get('get_state'))", timeout=240000)
    return page


def test_the_desktop_page_never_docks_its_turn_controls_over_a_narrow_window(chromium, base):
    page = _open(chromium, base, "pc.html", 360, 740)
    page.wait_for_selector("#view-hotbar", timeout=60000)
    assert page.locator("#actions-dock.mobile-docked").count() == 0
    page.context.close()


def test_a_toast_never_takes_a_click_from_what_is_under_it(chromium, base):
    page = _open(chromium, base, "index.html", 360, 740)
    hit = page.evaluate("""(() => {
        const toast = document.getElementById('achievement-toast');
        document.getElementById('achievement-toast-text').textContent = 'A long message '.repeat(8);
        toast.hidden = false;
        toast.classList.add('visible');
        const box = toast.getBoundingClientRect();
        const top = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
        return toast.contains(top);
    })()""")
    assert hit is False
    page.context.close()
