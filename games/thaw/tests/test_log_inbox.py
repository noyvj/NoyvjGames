"""R4-THMO-3: science log entries can be marked read (swipe on a phone, or their button), with an unread count."""

import pytest

from browser_helpers import open_game
from test_phone_tabs import _phone


def _melt(game_env):
    m = game_env.module
    m.region.temperature = 9.5
    game_env.advance_round()
    assert m.science_log
    return m


def test_entries_start_unread_and_the_count_shows(game_env):
    m = _melt(game_env)
    assert game_env.elements["science-log-unread"].innerText == f"{len(m.science_log)} new"
    html = game_env.elements["science-log-list"].innerHTML
    assert 'data-read-index="0"' in html and "log-entry--read" not in html
    assert all("read" not in entry for entry in m.science_log)


def test_marking_read_files_the_card_and_survives_a_save(game_env):
    m = _melt(game_env)
    total = len(m.science_log)
    assert m.set_log_read(0, True) and not m.set_log_read(0, True)
    assert not m.set_log_read(999, True) and not m.set_log_read(True, True)
    m.render()
    assert game_env.elements["science-log-unread"].innerText == (f"{total - 1} new" if total > 1 else "")
    assert "log-entry--filed" in game_env.elements["science-log-list"].innerHTML
    state = m.get_state()
    m.set_log_read(0, False)
    m.load_state(state)
    assert m.science_log[0]["read"] is True


def test_an_old_save_loads_with_everything_unread(game_env):
    m = _melt(game_env)
    state = m.get_state()
    assert all("read" not in entry for entry in state["science_log"])
    m.load_state(state)
    assert m.unread_count() == len(m.science_log)


def test_a_pinned_card_is_never_filed_away(game_env):
    m = _melt(game_env)
    m.set_log_pinned(0, True)
    m.set_log_read(0, True)
    assert "log-entry--filed" not in m._entry_classes(m.science_log[0])


SWIPE_CARD = """() => {
  const el = document.querySelector('#science-log-list .log-entry:not(.log-entry--read)');
  const r = el.getBoundingClientRect();
  const make = x => new Touch({identifier: 2, target: el, clientX: x, clientY: r.top + 10});
  const fire = (type, list, changed) => el.dispatchEvent(new TouchEvent(type, {bubbles: true, touches: list, changedTouches: changed}));
  fire('touchstart', [make(200)], [make(200)]);
  fire('touchmove', [make(60)], [make(60)]);
  fire('touchend', [], [make(60)]);
}"""


def test_swipe_and_button_on_a_phone(base):
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        browser, page = _phone(p, base)
        page.evaluate("() => { for (let i = 0; i < 14; i++) document.getElementById('advance-round-button').click(); }")
        page.click("#focus-dot-log")
        assert page.evaluate("document.getElementById('science-log-details').open")
        total = page.locator("#science-log-list .log-entry").count()
        assert total >= 2
        assert page.inner_text("#log-tab-badge") == str(total)
        page.evaluate(SWIPE_CARD)
        assert page.inner_text("#log-tab-badge") == str(total - 1)
        assert page.locator("#science-log-list .log-entry:visible").count() == total - 1
        button = page.locator("#science-log-list .log-read-button[aria-pressed='false']").first
        box = button.bounding_box()
        assert box["width"] >= 44 and box["height"] >= 44
        button.press("Enter")
        assert page.locator("#science-log-list .log-entry:visible").count() == total - 2
        page.click("#log-show-read")
        assert page.locator("#science-log-list .log-entry:visible").count() == total
        page.click("#log-mark-all-read")
        assert page.is_hidden("#log-tab-badge")
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        assert not page.page_errors, page.page_errors
        browser.close()


def test_a_wide_screen_keeps_the_plain_log(base):
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        browser, page = open_game(p, base, width=1280, height=800)
        page.evaluate("() => { for (let i = 0; i < 14; i++) document.getElementById('advance-round-button').click();"
                      " document.getElementById('science-log-details').open = true; }")
        assert not page.is_visible("#log-mark-all-read")
        assert not page.is_visible("#science-log-unread")
        assert not page.is_visible("#science-log-list .log-read-button")
        browser.close()
