"""Herd's phone view in a real browser at 320px (R4-HEMO-1, -5, -6, -9, -10)."""

import contextlib

from browser_helpers import open_game


@contextlib.contextmanager
def phone(base, width=320, height=640):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        yield page
        assert not page.errors, page.errors
        browser.close()


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def click(page, selector):
    page.evaluate("s => document.querySelector(s).click()", selector)


def test_the_undo_bar_takes_back_the_last_lever(base):
    with phone(base) as page:
        assert page.is_hidden("#buy-undo-bar")
        click(page, "#grow-herd-button")
        page.wait_for_selector("#buy-undo-bar", state="visible")
        assert "Bought Herd for" in page.inner_text("#buy-undo-text")
        assert no_sideways_scroll(page)
        page.click("#buy-undo-button")
        assert page.is_hidden("#buy-undo-bar")
        assert page.inner_text("#herd-display") == "Herd size: 0"
        click(page, "#grow-herd-button")
        click(page, "#advance-round-button")
        assert page.is_hidden("#buy-undo-bar")


def test_the_flip_card_turns_to_the_unchecked_farm_and_back(base):
    with phone(base) as page:
        click(page, "#grow-herd-button")
        click(page, "#advance-round-button")
        assert page.inner_text("#farm-flip-title") == "Your farm"
        page.click("#farm-flip")
        assert page.get_attribute("#farm-flip", "aria-pressed") == "true"
        assert "Unchecked farm" in page.inner_text("#farm-flip-title")
        assert page.inner_text("#baseline-score-display") in page.text_content("#farm-flip-numbers")
        page.click("#farm-flip")
        assert page.inner_text("#farm-flip-title") == "Your farm"
        assert no_sideways_scroll(page)


PULL = """([dx, dy]) => {
  const el = document.getElementById('pasture-visual'), r = el.getBoundingClientRect(), x = r.left + 40, y = r.top + 10;
  const t = (a, b) => new Touch({ identifier: 1, target: el, clientX: a, clientY: b });
  const fire = (type, list) => el.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, touches: list, changedTouches: list }));
  fire('touchstart', [t(x, y)]);
  fire('touchmove', [t(x + dx, y + dy)]);
  fire('touchend', []);
}"""


def test_a_pull_down_only_brings_up_the_tick_and_the_tick_advances(base):
    with phone(base) as page:
        page.evaluate(PULL, [0, -90])
        page.evaluate(PULL, [90, 20])
        page.evaluate(PULL, [0, 30])
        assert page.is_hidden("#pull-confirm")
        page.evaluate(PULL, [0, 90])
        assert page.is_visible("#pull-confirm")
        assert page.inner_text("#round-display") == "Round 1"       # the pull itself advances nothing
        page.click("#pull-confirm-no")
        assert page.is_hidden("#pull-confirm") and page.inner_text("#round-display") == "Round 1"
        page.evaluate(PULL, [0, 90])
        page.click("#pull-confirm-yes")
        assert page.is_hidden("#pull-confirm") and page.inner_text("#round-display") == "Round 2"
        assert no_sideways_scroll(page)


def test_the_report_card_is_one_card_per_screen(base):
    with phone(base) as page:
        click(page, "#report-card-toggle-button")
        assert page.locator(".report-page").count() == 4
        assert page.locator(".report-page-title").all_text_contents() == ["Score", "Methane", "Funds", "Herd"]
        box = page.locator(".report-stack").bounding_box()
        assert page.locator(".report-page").first.bounding_box()["width"] >= box["width"] - 2
        page.locator("[data-report-step='1']").click()
        page.wait_for_function("document.querySelector('.report-count').textContent === 'Card 2 of 4'")
        click(page, "#grow-herd-button")                       # the card is written again: the place is kept
        page.wait_for_function("document.querySelector('.report-stack').scrollLeft > 0")
        assert page.inner_text(".report-count") == "Card 2 of 4"
        page.evaluate("document.querySelector('.report-stack').scrollLeft = 0")
        page.wait_for_function("document.querySelector('.report-count').textContent === 'Card 1 of 4'")
        assert no_sideways_scroll(page)
