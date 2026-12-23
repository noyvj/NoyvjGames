"""CH-6: the report dialog sends only on Send report, exactly what it showed, and fails quietly."""

import json

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_prepare_shows_then_send_posts_exactly_that(base):
    posts = []
    status = {"code": 404}

    def answer(route, request):
        if request.method == "POST":
            posts.append(json.loads(request.post_data))
        route.fulfill(status=status["code"], content_type="application/json", body="{}",
                      headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"})

    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.route("**/claim-reports", answer)   # added after open_game's abort rule, so it answers first
        page.evaluate("window.ChronicleApp.openReport({id: 'c-e-washington-oath-date', set: 'presidents-sample', text: 'x'}, null)")
        assert page.is_hidden("#report-send-button")
        page.select_option("#report-reason", "wrong_date")
        page.fill("#report-note", "looks off")
        page.click("#report-build-button")
        shown = json.loads(page.inner_text("#report-payload"))
        assert posts == [] and page.is_visible("#report-send-button")
        page.fill("#report-note", "looks off indeed")               # a changed note must be prepared again
        assert page.is_hidden("#report-send-button") and page.is_hidden("#report-payload")
        page.click("#report-build-button")
        shown = json.loads(page.inner_text("#report-payload"))
        page.click("#report-send-button")
        page.wait_for_function("document.querySelector('#report-notice').textContent.includes('could not be sent')")
        status["code"] = 200
        page.click("#report-send-button")
        page.wait_for_function("document.querySelector('#report-notice').textContent === 'Report sent. Thank you.'")
        assert posts == [shown, shown] and shown["note"] == "looks off indeed"
        assert page.is_disabled("#report-send-button") and page.page_errors == []
        browser.close()
