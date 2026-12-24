"""AN-17: Easy opens the charted-water helper early, Hard is page-only (the helpers are off); nothing is saved."""

import json

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401


def test_easy_unlocks_the_helper_in_the_engine_only_while_asked():
    import game
    game.handle(json.dumps({"action": "reset"}))
    normal = json.loads(game.handle(json.dumps({"action": "open", "easy": False})))
    assert normal["helpers"]["current_unlocked"] is False
    easy = json.loads(game.handle(json.dumps({"action": "open", "easy": True})))
    assert easy["helpers"]["current_unlocked"] is True and "easy" not in json.dumps(game.get_state())
    assert json.loads(game.handle(json.dumps({"action": "open", "easy": False})))["helpers"]["current_unlocked"] is False


def test_the_page_offers_the_choice_and_hard_turns_the_helpers_off(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#chart-holder svg")
        flag = page.locator("#naive-flag-button")
        assert flag.get_attribute("aria-disabled") is None and page.locator("#method-tip").is_hidden()
        page.evaluate("NoyvjDifficulty.set('dead-reckoning', 'hard')")
        assert flag.get_attribute("aria-disabled") == "true"
        page.evaluate("NoyvjDifficulty.set('dead-reckoning', 'easy')")
        assert flag.get_attribute("aria-disabled") is None and page.locator("#method-tip").is_visible()
        assert page.locator("#current-flag-button").get_attribute("aria-disabled") is None
        assert not page.page_errors
        browser.close()
