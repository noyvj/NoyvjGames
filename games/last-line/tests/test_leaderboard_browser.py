"""The opt-in leaderboard and the difficulty choice in the real page. The backend is faked here; nothing reaches the live one."""

import json

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def fake_backend(page, calls):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}

    def answer(route, request):
        if request.method == "OPTIONS":
            return route.fulfill(status=204, headers=cors)
        calls.append((request.method, request.url.split(".dev")[1].split("?")[0], request.post_data_json if request.post_data else None))
        data = {"accepted": True} if request.method == "POST" else {"entries": [], "suppressed": True, "min_visible": 3}
        return route.fulfill(status=200, headers=cors, content_type="application/json", body=json.dumps(data))

    page.route("https://noyvjgames.fastapicloud.dev/**", answer)


def play_until_the_line_falls(page):
    for _ in range(40):
        if page.is_visible('[data-testid="last-line-result-new"]'):
            return
        page.click('[data-testid="last-line-send"]')
        page.wait_for_selector("#replay-bar:not([hidden])")
        page.click('[data-testid="last-line-skip"]')
    raise AssertionError("an undefended tower should have fallen")


def test_nothing_is_posted_without_the_tick_and_a_fallen_run_posts_with_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            calls = []
            fake_backend(page, calls)
            play_until_the_line_falls(page)
            stored = page.evaluate("JSON.parse(localStorage.getItem('lb2-best:last-line:endless_best_wave') || 'null')")
            assert stored is None or stored["alltime"]["score"] >= 1
            assert not [c for c in calls if c[0] == "POST"]

            page.evaluate("localStorage.setItem('hub_bearer_token', 'test-token');"
                          "localStorage.setItem('lb-optin:last-line:endless_best_wave', 'true');"
                          "localStorage.removeItem('lb2-best:last-line:endless_best_wave')")
            # a second run: two waves with a tower, then another run takes its place
            page.click('[data-testid="last-line-result-new"]')
            page.click('[data-testid="last-line-chip-A"]')
            page.click('[data-testid="last-line-build-thorn"]')
            page.click('[data-testid="last-line-send"]')
            page.wait_for_selector("#replay-bar:not([hidden])")
            page.click('[data-testid="last-line-skip"]')
            page.click('[data-testid="last-line-new-run"]')
            page.get_by_role("button", name="Start over", exact=True).click()
            page.wait_for_timeout(500)
            posted = [c for c in calls if c[0] == "POST"]
            assert len(posted) == 1 and posted[0][1] == "/scores", calls
            body = posted[0][2]
            assert body["game"] == "last-line" and body["board"] == "endless_best_wave" and body["score"] == 1
            assert body["opt_in"] is True and body["detail"].startswith("LASTLINE-") and body["detail"].endswith(", Normal")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_difficulty_choice_changes_a_fresh_runs_lives_and_is_remembered(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=360, height=800)
        try:
            assert page.inner_text("#stat-lives") == "20/20"
            page.locator("#difficulty-slot input[value=hard]").check()
            assert page.inner_text("#stat-lives") == "15/15"
            page.reload()
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            assert page.inner_text("#stat-lives") == "15/15"
            page.evaluate("window.NoyvjDifficulty.set('last-line', 'easy')")
            assert page.inner_text("#stat-lives") == "30/30"
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert page.page_errors == []
        finally:
            browser.close()
