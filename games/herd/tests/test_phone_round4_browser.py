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
