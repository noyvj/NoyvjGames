"""The optional systems in the real page: the buttons are written by Python as HTML and served by one delegated click
listener, which only a real browser proves (a Pyodide proxy, event.target.closest)."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_seasons_button_works_and_the_season_is_written_under_the_round(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.is_hidden("#season-display")
        page.evaluate("document.querySelector('#extras-body').closest('details').open = true")
        page.click("button[data-act='toggle:seasons']")
        page.wait_for_function("!document.getElementById('season-display').hidden")
        assert "Spring" in page.inner_text("#season-display")
        assert page.get_attribute("#region-visual", "data-season") == "spring"
        assert page.get_attribute("button[data-act='toggle:seasons']", "aria-pressed") == "true"
        page.click("#advance-round-button")
        page.wait_for_function("document.getElementById('round-display').innerText.includes('2')")
        assert "Spring" in page.inner_text("#season-display")
        page.click("button[data-act='toggle:seasons']")
        page.wait_for_function("document.getElementById('season-display').hidden")
        assert page.page_errors == []
        browser.close()


def test_a_grant_appears_in_the_decision_card_and_pays_when_the_goal_is_met(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelector('#extras-body').closest('details').open = true")
        page.click("button[data-act='toggle:grants']")
        for expected in ("2", "3", "4"):
            page.click("#advance-round-button")
            page.wait_for_function(f"document.getElementById('round-display').innerText.includes('{expected}')")
        page.wait_for_function("!document.getElementById('decision-card').hidden")
        assert "Language Hub Grant" in page.inner_text("#decision-card")
        funds_before = int(page.inner_text("#funds-display").split(":")[1])
        page.click("#services-invest-button")
        page.click("#services-invest-button")
        assert "pays out when this round ends" in page.inner_text("#decision-card")
        page.click("#advance-round-button")
        page.wait_for_function("document.getElementById('round-display').innerText.includes('5')")
        assert "Grant paid" in page.inner_text("#decision-card")
        assert int(page.inner_text("#funds-display").split(":")[1]) > funds_before
        assert page.page_errors == []
        browser.close()


def test_a_council_vote_appears_when_funds_cover_only_one_purchase_and_refunds_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelector('#extras-body').closest('details').open = true")
        page.click("button[data-act='toggle:votes']")
        for _ in range(14):  # 300 funds down to 20: one purchase left, not two
            page.click("#housing-invest-button")
        assert page.inner_text("#funds-display") == "Funds: 20"
        page.wait_for_function("!document.getElementById('decision-card').hidden")
        assert "Council vote" in page.inner_text("#decision-card")
        page.click("button[data-act='vote:housing']")
        page.wait_for_function("document.getElementById('decision-card').innerText.includes('backed Housing')")
        page.click("#housing-invest-button")
        assert page.inner_text("#funds-display") == "Funds: 3"  # 20 spent, 15% (3 funds) back
        assert page.page_errors == []
        browser.close()


def test_a_surge_round_offers_three_emergency_responses(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelector('#extras-body').closest('details').open = true")
        page.click("#calendar-toggle-button")
        page.click("button[data-act='toggle:emergency']")
        for n in range(2, 13):  # round 12 is the first Arrivals surge
            page.click("#advance-round-button")
            page.wait_for_function(f"document.getElementById('round-display').innerText === 'Round {n}'")
        page.wait_for_function("document.getElementById('decision-card').innerText.includes('Emergency response')")
        assert page.locator("#decision-card button[data-act^='emergency:']").count() == 3
        funds = int(page.inner_text("#funds-display").split(":")[1])
        page.click("button[data-act='emergency:shelter']")
        page.wait_for_function("document.getElementById('decision-card').innerText.includes('Response in force')")
        assert int(page.inner_text("#funds-display").split(":")[1]) == funds - 30
        assert page.page_errors == []
        browser.close()


def test_hiring_an_advisor_and_using_its_special_in_the_page(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelector('#advisors-body').closest('details').open = true")
        page.click("button[data-act='advisor:hire:logistics_chief']")
        assert page.inner_text("#funds-display") == "Funds: 260"
        page.click("button[data-act='advisor:special:logistics_chief']")
        assert page.inner_text("#funds-display") == "Funds: 285"
        assert page.is_disabled("button[data-act='advisor:special:logistics_chief']")
        assert "ready in 6 rounds" in page.inner_text("#advisors-body")
        page.click("button[data-act='advisor:fire:logistics_chief']")
        assert page.inner_text("#funds-display") == "Funds: 305"
        assert page.page_errors == []
        browser.close()


def test_a_finished_run_lands_in_the_region_archive_and_can_be_charted(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("window.pyodide.runPython('import drift_model_region as m; m.region.round_number = 49')")
        page.evaluate("window.pyodide.runPython('import drift_model_region as m; m.region.region_name = \"Test Harbour\"')")
        for expected in ("50", "51"):
            page.click("#advance-round-button")
            page.wait_for_function(f"document.getElementById('round-display').innerText === 'Round {expected}'")
        assert page.evaluate("window.pyodide.runPython('import drift_archive; len(drift_archive.archive)')") == 1
        page.click("#collection-toggle-button")
        page.wait_for_function("document.getElementById('collection-list').innerText.includes('Region Archive (1 of 12 kept)')")
        assert "Test Harbour, Gentle" in page.inner_text("#collection-list")
        page.click("button[data-act='archive:pick:0']")
        page.wait_for_function("document.querySelectorAll('#collection-list svg.archive-chart polyline').length === 1")
        assert page.get_attribute("button[data-act='archive:pick:0']", "aria-pressed") == "true"
        assert page.page_errors == []
        browser.close()
