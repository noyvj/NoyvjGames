"""R4-CLP: the "made for you" features in a real page, at a phone width and a desktop width."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

SIZES = [(320, 720), (1280, 800)]


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("width,height", SIZES)
def test_progress_line_and_checklist(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        assert page.inner_text("#understood-line").startswith("Things I understand: 0")
        page.click("#checklist-toggle-button")
        assert "0 of " in page.inner_text("#checklist-body")
        page.click("#checklist-body summary >> nth=0")
        assert page.locator("#checklist-body .note-list li >> visible=true").count() >= 5
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_goals_strip_shows_three_and_a_tap_goes_there(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        assert page.locator("#goals-list button").count() == 3
        page.locator("#goals-list button").first.click()
        page.mouse.wheel(0, 1500)
        assert page.locator("#goals-strip").bounding_box()["y"] >= -1        # still in view after scrolling
        assert page.locator("#goals-strip").bounding_box()["height"] < 130
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_welcome_back_card_shows_only_with_progress(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        assert page.locator("#welcome-card").is_hidden()
        page.evaluate("""localStorage.setItem('chronicle:state', JSON.stringify({schema: 3,
            sets: {'presidents-sample': {learned: ['e-washington-oath']}}}))""")
        page.reload()
        page.wait_for_function("!document.querySelector('#welcome-card').hidden", timeout=90000)
        assert "where you left off" in page.inner_text("#welcome-where")
        assert page.locator("#welcome-next button").count() == 3 and no_sideways_scroll(page)
        page.click("#welcome-close-button")
        assert page.locator("#welcome-card").is_hidden() and page.page_errors == []
        browser.close()


def seeded(page, state):
    """Start from a saved state, the way a returning player does."""
    page.evaluate("s => localStorage.setItem('chronicle:state', JSON.stringify(s))", state)
    page.reload()
    page.wait_for_function("!document.querySelector('#welcome-card').hidden", timeout=90000)
    page.click("#welcome-close-button")


LEARNED = ["e-washington-oath", "e-farewell", "e-jefferson-oath", "e-louisiana", "e-capitol-burned", "e-removal-act",
           "e-fort-sumter", "e-emancipation", "e-gettysburg", "c-bastille", "c-waterloo"]
SEED = {"schema": 3, "sets": {"presidents-sample": {"learned": LEARNED}}}


@pytest.mark.parametrize("width,height", SIZES)
def test_same_year_panel(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#year-toggle-button")
        page.click("#year-chips button >> text=1789")
        body = page.inner_text("#year-body")
        assert "2 moments" in body and "Sources (" in body
        page.click("#year-body summary >> nth=0")
        assert "read 2026-" in page.inner_text("#year-body")
        page.fill("#year-input", "1500")
        page.press("#year-input", "Enter")
        assert "Nothing you have found" in page.inner_text("#year-body")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_puzzle_shelf(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#shelf-toggle-button")
        page.fill("#shelf-name", "First one")
        page.press("#shelf-name", "Enter")
        assert "First one" in page.inner_text("#shelf-list")
        page.click("#shelf-list button >> text=Play again")
        assert "Playing First one" in page.inner_text("#shelf-message")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_restore_point_rewinds(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#shelf-toggle-button")
        page.fill("#restore-name", "empty board")
        page.click("#restore-save-button")
        page.locator("#tray .card").first.click()
        page.locator("#slots .slot").first.click()
        left = page.locator("#tray .card").count()
        page.click("#restore-list button >> text=Rewind to here")
        assert page.locator("#tray .card").count() == left + 1
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_class_review(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#class-toggle-button")
        page.click("#class-body button >> text=Start five cards")
        for n in range(1, 6):
            assert "Card %d of 5" % n in page.inner_text("#class-body")
            page.locator("#class-body .opt-btn").first.click()
            assert no_sideways_scroll(page)
            page.click("#class-body button >> text=Next card")
        assert "Done: " in page.inner_text("#class-body") and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_slow_gallery(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#gallery-toggle-button")
        assert "1 of 11" in page.inner_text("#gallery-stage") and "Sources" in page.inner_text("#gallery-stage")
        assert page.get_attribute("#gallery-play-button", "aria-pressed") == "true"
        page.click("#gallery-play-button")
        page.click("#gallery-next-button")
        assert "2 of 11" in page.inner_text("#gallery-stage") and no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_droid_reacts_without_words_and_can_be_switched_off(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        assert page.locator("#droid").is_visible() and page.inner_text("#droid").strip() == ""
        page.click("#mode-review-button")
        assert page.get_attribute("#droid", "data-face") == "look"
        page.click("#settings-toggle-button")
        page.uncheck("#droid-checkbox")
        page.uncheck("#footnotes-checkbox")
        assert page.locator("#droid").is_hidden() and page.locator("#footnote").is_hidden()
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_bed_mode_places_and_returns_with_one_tap(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#sleep-toggle-button")
        cards = page.locator("#tray .card")
        total = cards.count()
        cards.first.click()
        assert page.locator("#tray .card").count() == total - 1
        assert page.locator("#tray .card").first.bounding_box()["height"] >= 56
        page.locator("#slots .slot").first.click()
        assert page.locator("#tray .card").count() == total
        assert page.evaluate("document.querySelector('#tray .card').draggable") is False
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_glitch_hunt(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#drill-toggle-button")
        page.click("#drill-body button >> text=Start a passage")
        for n in range(4):
            if "Caught it" in page.inner_text("#drill-body"):
                break
            page.click("#drill-body .note-list > li >> nth=%d >> button >> nth=0" % n)
        assert "Caught it" in page.inner_text("#drill-body") and "Glitches caught: 1." in page.inner_text("#drill-body")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_logic_grid(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#logic-toggle-button")
        page.click("#logic-body button >> text=Start a grid")
        assert page.locator("#logic-body .logic-cell").count() == 25 and page.locator("#logic-body .logic-clues li").count() >= 2
        cell = page.locator("#logic-body .logic-cell").first
        cell.click()
        assert "crossed out" in page.locator("#logic-body .logic-cell").first.get_attribute("aria-label")
        page.click("#logic-body button >> text=Check the ticks")
        assert "Tick one place" in page.inner_text("#logic-body")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_shortest_chain(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#chain-toggle-button")
        page.click("#chain-body button >> text=Start a chain")
        assert "Goal: " in page.inner_text("#chain-body")
        page.locator("#chain-body .opt-btn").first.click()
        assert page.locator("#chain-body .message-line").inner_text()
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_case_file(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#case-toggle-button")
        page.click("#case-body button >> text=Open a case")
        page.click("#case-body button >> text=Open clue: The century")
        assert "It happened in the" in page.inner_text("#case-body")
        for i in range(8):
            if "star" in page.inner_text("#case-body").split("Which moment is it?")[1]:
                break
            page.locator("#case-body .opt-btn").nth(i).click()
        assert "Cases closed: 1." in page.inner_text("#case-body")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_timeline_for_two(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#pair-toggle-button")
        page.click("#pair-new-button")
        page.locator("#pair-body .class-options button").first.click()
        page.locator("#pair-body .pair-slots button").first.click()
        code = page.inner_text("#pair-body .pair-code")
        assert code.startswith("CH2.") and "(yours)" in page.inner_text("#pair-body .pair-slots")
        page.fill("#pair-code-input", code)
        page.press("#pair-code-input", "Enter")
        assert page.locator("#pair-error").inner_text() == "" and no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_vault(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#vault-toggle-button")
        assert page.locator("#vault-room .vault-case.lit").count() > 9
        assert page.locator("#vault-room .vault-case:not(.lit)").count() > 9
        page.locator("#vault-room .vault-case.lit").first.click()
        page.click("#vault-about button >> text=Open in the archive")
        assert page.locator("#archive-panel").is_visible() and no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_dig_site(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#dig-toggle-button")
        top = page.locator("#dig-body .dig-grid").first.locator(".dig-tile")
        for i in range(top.count()):
            top.nth(i).click()
        assert page.locator("#dig-body .dig-grid").count() == 2          # the next layer opened
        assert "Artefacts dug up: " in page.inner_text("#dig-body") and page.inner_text("#dig-said")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_historians_tree(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#tree-toggle-button")
        assert "Points to spend: " in page.inner_text("#tree-body")
        page.click("#tree-body button >> text=Open Gap lens")
        assert "years between" in page.inner_text("#tree-lens")
        page.click("#tree-body button >> text=View: Gap lens")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_world_mosaic(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, dict(SEED, practice={"logic": ["a", "b", "c"], "chain": ["d"]}))
        page.click("#mosaic-toggle-button")
        text = page.inner_text("#mosaic-body")
        assert "Tiles laid: 4 of " in text
        assert page.locator(".mosaic-art polygon").count() >= 2 and page.locator(".mosaic-art .mosaic-empty").count() > 20
        page.locator("#mosaic-panel").screenshot(path="/private/tmp/claude-501/-Users-alexhart-BCM-Project-folder-bcm206/16b56002-fd33-4675-b592-acdd8a6adbd3/scratchpad/mosaic%d.png" % width)
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_archivist(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        seeded(page, SEED)
        page.click("#archivist-toggle-button")
        assert page.locator(".archivist-lamp").count() == 1
        page.locator("#archivist-body .class-options button").first.click()
        assert page.locator("#archivist-body .scrap").count() == 5
        for _try in range(30):
            left = page.locator("#archivist-body .scrap")
            if left.count() == 0:
                break
            left.first.click()
            gaps = page.locator("#archivist-body .pair-slots button:not([disabled])")
            gaps.nth(_try % gaps.count()).click()
        assert "Shelves restored: 1 of" in page.inner_text("#archivist-body")
        assert "Sources (" in page.inner_text("#archivist-body")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_diplomats_seat(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#seat-toggle-button")
        page.click("#seat-body button >> text=Take a seat")
        page.click("#seat-body button >> text=Carry on")
        page.click("#seat-body button >> text=Carry on")
        page.click("#seat-body button >> text=Move the line farther west")
        page.click("#seat-body button >> text=Carry on")
        text = page.inner_text("#seat-body")
        assert "370 leagues" in text and "Sources (" in text and "Move the line farther west." in text
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", SIZES)
def test_letters_from_a_witness(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.click("#letters-toggle-button")
        page.click("#letters-body button >> text=Open the first letter")
        for his in ("Go back to bed", "Tell the King", "Ride with the cart", "Bury them both", "down the river"):
            page.click("#letters-body .class-options button >> text=" + his)
            assert "What his diary says he did" in page.inner_text("#letters-body")
            page.locator("#letters-body button.primary").click()
        text = page.inner_text("#letters-body")
        assert "you went his way every time" in text and "Pudding Lane" in text
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()
