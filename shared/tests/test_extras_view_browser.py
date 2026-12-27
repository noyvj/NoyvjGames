"""R4-XG-15 photo mode, R4-XG-2 replay the tips, R4-XG-7 new-feature dots."""

import pytest

from extras_support import open_demo, open_tools


@pytest.mark.parametrize("size", [(360, 740), (1280, 800)])
def test_photo_mode_hides_the_menus_and_the_leaving_tap_does_nothing_else(chromium, size):
    harness = open_demo(chromium, size=size)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-tool-photo")
    assert not page.is_visible(".game-toolbar") and page.is_visible("#noyvj-photo-note")
    page.wait_for_timeout(100)
    box = page.evaluate("(() => { const r = document.getElementById('howto-toggle-button').getBoundingClientRect(); return [r.x + 5, r.y + 5]; })()")
    page.mouse.click(*box)
    assert page.is_visible(".game-toolbar") and not page.is_visible("#howto-panel")
    page.evaluate("window.NoyvjPhoto.start()")
    page.wait_for_timeout(100)
    page.keyboard.press("Escape")
    assert page.is_visible(".game-toolbar")
    page.click("#howto-toggle-button")               # and the page works as before
    assert page.is_visible("#howto-panel")
    assert not harness.errors
    harness.close()


def test_replay_tips_clears_only_the_seen_marks(chromium):
    harness = open_demo(chromium, script="window.started = 0; document.getElementById('tutorial-restart-button')"
                                         ".addEventListener('click', () => { window.started += 1; });")
    page = harness.page
    page.evaluate("localStorage.setItem('tutorial-seen:demo', '1'); localStorage.setItem('savecode:demo', 'AAAA-BBBB')")
    page.click("#settings-toggle-button")
    page.click("#settings-panel .noyvj-tips-button")
    page.click("#noyvj-tips-tutorial")
    assert page.evaluate("[localStorage.getItem('tutorial-seen:demo'), localStorage.getItem('savecode:demo'), window.started]") \
        == [None, "AAAA-BBBB", 1]
    page.evaluate("document.getElementById('settings-panel').innerHTML = '<h2>Settings</h2>'")
    page.wait_for_selector("#settings-panel .noyvj-tips-button")
    open_tools(harness)
    assert page.is_visible("#noyvj-tool-tips")
    harness.close()


def test_first_visit_has_no_dots_and_a_new_button_gets_one_until_opened(chromium):
    harness = open_demo(chromium)
    page = harness.page
    assert page.query_selector(".noyvj-dot") is None
    page.evaluate("""(() => { const known = JSON.parse(localStorage.getItem('noyvj-extras:features:demo'));
      localStorage.setItem('noyvj-extras:features:demo', JSON.stringify(known.filter((id) => id !== 'achievements-toggle-button'))); })()""")
    page.reload()
    page.wait_for_selector("#achievements-toggle-button .noyvj-dot")
    assert page.eval_on_selector_all(".noyvj-dot", "nodes => nodes.length") == 1
    page.evaluate("document.getElementById('achievements-toggle-button').textContent = 'Achievements (2)'")
    page.wait_for_selector("#achievements-toggle-button .noyvj-dot")          # survives the game relabelling it
    page.click("#achievements-toggle-button")
    assert page.query_selector(".noyvj-dot") is None
    page.reload()
    page.wait_for_selector("#noyvj-tools-button")
    page.wait_for_timeout(200)
    assert page.query_selector(".noyvj-dot") is None
    harness.close()


def test_dots_can_be_switched_off(chromium):
    harness = open_demo(chromium, init_scripts=["localStorage.setItem('noyvj-extras:features:demo', '[]')"])
    page = harness.page
    page.wait_for_selector(".noyvj-dot")
    open_tools(harness)
    page.click("#noyvj-toggle-dots")
    assert page.query_selector(".noyvj-dot") is None
    harness.close()
