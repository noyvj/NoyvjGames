"""R4-HCMO-1, -4, -5, -10: the phone layout for planning, playing and replaying a heist.

Drives index.html at 320px and 1280px (skipped without Playwright or the CDN). Nothing reaches the live backend."""

import pytest

from browser_helpers import open_game

SWIPE = """([selector, dx, dy]) => {
  const el = document.querySelector(selector), box = el.getBoundingClientRect();
  const make = (x, y) => new Touch({identifier: 1, target: el, clientX: x, clientY: y});
  const x = box.left + box.width / 2, y = box.top + box.height / 2;
  el.dispatchEvent(new TouchEvent('touchstart', {bubbles: true, cancelable: true, touches: [make(x, y)], changedTouches: [make(x, y)]}));
  el.dispatchEvent(new TouchEvent('touchend', {bubbles: true, cancelable: true, touches: [], changedTouches: [make(x + dx, y + dy)]}));
}"""


def open_at(p, base, width=320, height=680):
    """A fresh browser context, so there is no saved career yet; a reload keeps what the test has done."""
    browser, page = open_game(p, base, width, height)
    page.wait_for_function("window.HC && window.HC.view", timeout=90000)
    return browser, page


def to_plan(page, placements=()):
    page.evaluate("HC.send({action: 'new_career', seed: 11})")
    page.evaluate("HC.send({action: 'take_job', target: HC.view.board[0].id})")
    page.evaluate("HC.send({action: 'to_recruit'})")
    for cid in page.evaluate("HC.view.offer.map(c => c.id)")[:5]:
        page.evaluate("id => HC.send({action: 'hire', crew: id})", cid)
    page.evaluate("HC.send({action: 'confirm_crew'})")
    for lane, beat, cell in placements:
        page.evaluate("a => HC.send({action: 'place', lane: a[0], beat: a[1], cell: a[2]})", [lane, beat, cell])
    assert page.evaluate("HC.view.phase") == "plan"


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1


def rows_shown(page):
    return page.evaluate("""() => Array.from(document.querySelectorAll('#timeline .cell[data-beat="0"]'))
      .filter(c => c.getClientRects().length).map(c => +c.dataset.lane)""")


def test_one_crew_row_swipes_and_the_cell_sheet(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_at(p, base)
        to_plan(page)
        assert rows_shown(page) == [0]
        page.evaluate(SWIPE, ["#timeline .cell[data-lane='0']", 0, -90])
        assert rows_shown(page) == [1]
        page.evaluate(SWIPE, ["#timeline .cell[data-lane='1']", -90, -20])   # sideways: scrolling, not switching
        assert rows_shown(page) == [1]
        page.click("[data-testid=heist-crew-prev]")
        assert rows_shown(page) == [0]

        page.click("[data-testid=heist-cell-0-0]")
        assert page.is_visible("#cell-sheet")
        page.click("[data-testid=heist-sheet-sweet_talk]")
        assert page.locator("#cell-sheet").count() == 0
        assert page.evaluate("HC.view.plan.lanes[0][0].cell") == "sweet_talk"
        page.click("[data-testid=heist-cell-0-0]")
        assert "Odds" in page.inner_text("#cell-sheet")
        box = page.locator("[data-testid=heist-sheet-remove]").bounding_box()
        assert box["height"] >= 44
        page.click("[data-testid=heist-sheet-later]")
        assert page.evaluate("HC.view.plan.lanes[0][1].cell") == "sweet_talk"
        page.click("[data-testid=heist-cell-0-1]")
        page.keyboard.press("Escape")
        assert page.locator("#cell-sheet").count() == 0
        assert page.evaluate("document.activeElement.dataset.beat") == "1"
        page.keyboard.press("ArrowDown")          # the keyboard moves between crew too
        assert rows_shown(page) == [1] and page.evaluate("document.activeElement.dataset.lane") == "1"
        page.keyboard.press("Enter")
        assert page.is_visible("#cell-sheet")
        page.click("[data-testid=heist-sheet-close]")
        assert no_sideways_scroll(page)

        page.set_viewport_size({"width": 1280, "height": 800})
        assert rows_shown(page) == [0, 1, 2, 3, 4]
        assert not page.is_visible(".crew-switch")
        page.click("[data-testid=heist-cell-0-1]")
        assert page.locator("#cell-sheet").count() == 0
        assert not page.page_errors, page.page_errors
        browser.close()


def test_story_cards_play_the_job_with_taps(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_at(p, base)
        to_plan(page, [(0, 0, "sweet_talk"), (1, 1, "lockpick")])
        page.evaluate("HC.send({action: 'start_heist'})")
        cards = page.locator("#story-cards")
        assert cards.is_visible() and "The crew are in position" in cards.inner_text()
        page.mouse.click(160, 300)                        # a tap anywhere
        assert page.evaluate("HC.view.playback.cursor") == 1 and "Beat 1 of" in cards.inner_text()
        page.mouse.click(160, 300)
        assert "Beat 2 of" in cards.inner_text()
        page.evaluate(SWIPE, ["#story-cards .story-card", 120, 0])
        assert "Beat 1 of" in cards.inner_text() and page.evaluate("HC.view.playback.cursor") == 2
        page.keyboard.press("ArrowRight")
        assert "Beat 2 of" in cards.inner_text()
        assert no_sideways_scroll(page)
        page.click("[data-testid=heist-cards-close]")
        assert cards.is_hidden() and page.is_visible("#pb-log")
        page.click("[data-testid=heist-cards-open]")
        assert cards.is_visible()
        page.click("[data-testid=heist-cards-skip]")
        page.click("[data-testid=heist-cards-finish]")
        assert page.evaluate("HC.view.phase") == "payout" and cards.is_hidden()
        assert not page.page_errors, page.page_errors
        browser.close()


def test_no_story_cards_on_a_wide_screen(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_at(p, base, 1280, 800)
        to_plan(page)
        page.evaluate("HC.send({action: 'start_heist'})")
        assert page.locator("#story-cards:visible").count() == 0
        assert not page.is_visible("[data-testid=heist-cards-open]")
        assert not page.page_errors, page.page_errors
        browser.close()


def test_playback_comes_back_to_the_same_beat(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_at(p, base)
        to_plan(page, [(0, 0, "sweet_talk")])
        page.evaluate("HC.send({action: 'start_heist'})")
        for _ in range(3):
            page.click("[data-testid=heist-cards-next]")
        page.click("[data-testid=heist-cards-back]")
        assert "Beat 2 of" in page.inner_text("#story-cards")
        page.evaluate("HC.playback.toggle()")
        assert page.evaluate("HC.playback.playing()")
        page.evaluate("""() => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => true});
          document.dispatchEvent(new Event('visibilitychange')); }""")
        assert not page.evaluate("HC.playback.playing()")   # a pause never runs ahead
        page.evaluate("HC.playback.seek(2)")
        page.reload()
        page.wait_for_function("window.HC && window.HC.view && window.HC.view.phase === 'playback'", timeout=90000)
        page.wait_for_selector("#story-cards:visible")
        assert "Beat 2 of" in page.inner_text("#story-cards")
        assert page.evaluate("HC.view.playback.cursor") == 3 and not page.evaluate("HC.playback.playing()")
        page.evaluate("localStorage.setItem('heist-playback-place', 'not json')")
        page.reload()
        page.wait_for_selector("#story-cards:visible", timeout=90000)
        assert "Beat 3 of" in page.inner_text("#story-cards")
        assert not page.page_errors, page.page_errors
        browser.close()


def test_a_past_job_is_swiped_to_watch_again(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_at(p, base)
        assert page.locator("#past-jobs").is_hidden()
        to_plan(page, [(0, 0, "sweet_talk")])
        for action in ("start_heist", "skip", "finish", "back_to_board"):
            page.evaluate("a => HC.send({action: a})", action)
        assert page.is_visible("#past-jobs") and page.locator("#past-jobs-list li").count() == 1
        page.locator("#past-jobs-list li").scroll_into_view_if_needed()
        page.evaluate(SWIPE, ["#past-jobs-list li", -120, 0])
        cards = page.locator("#past-cards")
        assert cards.is_visible() and "beat 1 of" in cards.inner_text()
        page.mouse.click(160, 300)
        assert "beat 2 of" in cards.inner_text()
        page.keyboard.press("ArrowLeft")
        assert "beat 1 of" in cards.inner_text()
        page.keyboard.press("Escape")
        assert cards.is_hidden()
        page.click("[data-testid=heist-replay-0]")
        assert cards.is_visible()
        page.click("[data-testid=heist-replay-close]")
        assert page.evaluate("HC.view.phase") == "board" and no_sideways_scroll(page)
        page.set_viewport_size({"width": 1280, "height": 800})
        assert not page.is_visible("#past-jobs")
        assert not page.page_errors, page.page_errors
        browser.close()
