"""The floating theme and story pills must not cover anything on a phone: below 820px (or on a short screen) they sit in
the game's .game-toolbar, in the normal flow (shared/theme.js, window.NoyvjPills); wider, they float as before."""

import pytest

from conftest import Harness

PAGE = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="/shared/theme.js" data-floating-toggle></script><link rel="stylesheet" href="/shared/theme-light-games.css">
</head><body><main id="game">%s<p>text</p></main>
<script src="/shared/story-toggle.js" data-game-id="t" data-story-selectors="#none"></script></body></html>"""
TOOLBAR = '<div class="game-toolbar"><button type="button">Info</button></div>'
STATE = """() => ['theme-toggle-floating', 'story-toggle'].map((id) => {
  const e = document.getElementById(id);
  return [e.parentNode.className || e.parentNode.tagName, getComputedStyle(e).position, e.getBoundingClientRect().height];
})"""


def open_page(chromium, size, body=TOOLBAR):
    harness = Harness(chromium, size=size)
    harness.pages["/t.html"] = PAGE % body
    harness.goto()
    return harness


@pytest.mark.parametrize("size", [(360, 740), (768, 1024), (900, 420)])
def test_pills_sit_in_the_toolbar_on_narrow_or_short_screens(chromium, size):
    harness = open_page(chromium, size)
    for parent, position, height in harness.page.evaluate(STATE):
        assert parent == "game-toolbar" and position == "static" and height >= 44
    assert not harness.errors
    harness.close()


def test_pills_float_on_a_wide_screen_and_follow_a_resize(chromium):
    harness = open_page(chromium, (1280, 800))
    assert [s[:2] for s in harness.page.evaluate(STATE)] == [["BODY", "fixed"], ["BODY", "fixed"]]
    harness.page.set_viewport_size({"width": 360, "height": 740})
    harness.page.wait_for_function("document.getElementById('story-toggle').parentNode.className === 'game-toolbar'")
    harness.page.set_viewport_size({"width": 1280, "height": 800})
    harness.page.wait_for_function("document.getElementById('story-toggle').parentNode === document.body")
    harness.page.click("#theme-toggle-floating")
    assert harness.page.evaluate("document.documentElement.dataset.theme") in ("light", "dark")
    harness.close()


def test_without_a_toolbar_the_pills_keep_floating(chromium):
    harness = open_page(chromium, (360, 740), body="")
    assert [s[:2] for s in harness.page.evaluate(STATE)] == [["BODY", "fixed"], ["BODY", "fixed"]]
    harness.close()
