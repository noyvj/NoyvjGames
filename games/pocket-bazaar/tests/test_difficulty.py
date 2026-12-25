"""AN-17: the difficulty choice moves the day's star bars and the on-screen help, nothing else."""
import json

import pytest

import game
from day import STAR_BARS
from browser_helpers import base  # noqa: F401
from pagefiles import GAME_DIR


@pytest.fixture(autouse=True)
def fresh():
    game.stall.__init__()
    game._level = "normal"
    yield
    game.stall.__init__()
    game._level = "normal"


def stars_for(level, served, total):
    game.stall.open_day()
    day = game.stall.day
    day.served, day.total = served, total
    return day.summary(level)["stars"]


def test_the_bars():
    assert STAR_BARS["normal"] == (90, 60)
    assert stars_for("normal", 8, 10) == 2
    assert stars_for("easy", 8, 10) == 3
    assert stars_for("easy", 5, 10) == 2
    assert stars_for("hard", 9, 10) == 2
    assert stars_for("hard", 10, 10) == 3
    assert stars_for("hard", 7, 10) == 1


def test_renown_and_orders_are_the_same_on_every_level():
    seen = []
    for level in ("easy", "normal", "hard"):
        game.stall.__init__()
        game.handle(json.dumps({"action": "start_day", "difficulty": level}))
        queue = [c.to_dict() for c in game.stall.day.queue]
        day = game.stall.day
        day.served, day.left = day.total - 1, 1
        game.stall.close_day()
        seen.append((queue, game.stall.renown, game.stall.last["renown_gain"]))
    assert seen[0] == seen[1] == seen[2]


def test_a_bad_level_is_ignored():
    game.handle(json.dumps({"action": "open", "difficulty": "nightmare"}))
    assert game._level == "normal"


def test_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html


def test_the_page_tip_and_marks_follow_the_choice(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("NoyvjDifficulty.set('pocket-bazaar', 'easy')")
        page.click("#start-day-button")
        assert "Tip: the first in line wants" in page.inner_text("#selection-info")
        page.evaluate("NoyvjDifficulty.set('pocket-bazaar', 'hard')")
        assert "Tip:" not in page.inner_text("#selection-info")
        for _ in range(2):
            page.click(".crate-btn >> nth=0")
        page.locator("#board button.cell:not(:empty)").first.click()
        assert page.locator("#board .partner").count() == 0
        assert not page.page_errors
        browser.close()
