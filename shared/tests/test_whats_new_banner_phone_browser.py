"""shared/whats-new-banner.js on a phone: it arrives after the page and lies over it, so it must be one short row (long
entries used to fill the whole screen and push "Got it" past the bottom), with the entries behind a "Read" button."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import page_html  # noqa: E402

LOG = [{"date": "2026-12-%02d" % day, "entry": "A long note about what changed in this game. " * 8} for day in range(20, 27)]
SETUP = "localStorage.setItem('whats-new-seen:demo', '2026-01-01');"


def open_banner(harness, size):
    h = harness(size=size, init_scripts=[SETUP])
    body = ('<p>Board</p><script>window.CHANGELOG_JSON = %s;</script>'
            '<script src="/shared/whats-new-banner.js" data-game-id="demo"></script>') % json.dumps(json.dumps(LOG))
    h.pages["/t.html"] = page_html(body=body)
    h.goto()
    h.page.wait_for_selector("#whats-new-banner")
    return h


def height(page):
    return page.evaluate("document.querySelector('#whats-new-banner').getBoundingClientRect().height")


@pytest.mark.parametrize("size", [(360, 740), (390, 844)])
def test_the_banner_is_one_short_row_on_a_phone_until_read(harness, size):
    page = open_banner(harness, size).page
    assert height(page) <= 64
    assert not page.is_visible("#whats-new-banner-list")
    for button in ("#whats-new-banner-read", "#whats-new-banner-dismiss"):
        box = page.locator(button).bounding_box()
        assert min(box["width"], box["height"]) >= 44
    page.click("#whats-new-banner-read")
    assert page.is_visible("#whats-new-banner-list")
    assert page.get_attribute("#whats-new-banner-read", "aria-expanded") == "true"
    assert height(page) < size[1] * 0.65
    page.click("#whats-new-banner-dismiss")
    assert page.locator("#whats-new-banner").count() == 0
    assert page.evaluate("localStorage.getItem('whats-new-seen:demo')") == "2026-12-26"


def test_a_wide_screen_still_lists_the_entries_at_once(harness):
    page = open_banner(harness, (1280, 800)).page
    assert page.is_visible("#whats-new-banner-list")
    assert not page.is_visible("#whats-new-banner-read")
