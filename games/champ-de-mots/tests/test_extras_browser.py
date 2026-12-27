"""The small tools built in Python (champ_extras.py), driven in the real page: open the panel, use it, and check
nothing overflows a phone screen and the page raised no errors. One test per tool, one page boot each."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

NO_SIDEWAYS_SCROLL = "document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"


def test_study_timer_starts_runs_and_stops_on_a_phone_without_errors(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#focus-toggle-button")
        page.wait_for_selector("#focus-panel", state="visible")
        page.click("#focus-length-15-button")
        assert page.get_attribute("#focus-length-15-button", "aria-pressed") == "true"
        page.evaluate("window.CHAMP_MINIGAMES_HELD = true")  # no tick can land before the full time is read
        page.click("#focus-start-button")
        page.wait_for_selector("#focus-time-line")
        assert page.inner_text("#focus-time-line") == "Time left: 15:00"
        page.evaluate("window.CHAMP_MINIGAMES_HELD = false")
        page.wait_for_function("document.querySelector('#focus-time-line').innerText !== 'Time left: 15:00'", timeout=5000)
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        page.click("#focus-stop-button")
        assert "Nothing is lost" in page.inner_text("#focus-message")
        assert page.errors == []
        browser.close()


def _answer_text(page):
    return page.evaluate("pyodide.runPython('import __main__; __main__.runstate.current_question[\"answer\"]')")


def test_a_missed_answer_offers_a_sticker_that_is_kept_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#water-next-button")
        page.wait_for_selector("#practice-panel", state="visible")
        answer = _answer_text(page)
        wrong = page.locator("#practice-choices button", has_not_text=answer).first
        wrong.click()
        page.wait_for_selector("#practice-sticker-write-button")
        page.click("#practice-sticker-write-button")
        page.fill("#practice-sticker-input", "my own hook")
        page.press("#practice-sticker-input", "Enter")
        page.wait_for_selector("#practice-sticker-edit-button")
        assert "my own hook" in page.inner_text("#practice-sticker")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        page.click("#practice-close-button")
        page.click("#stickers-toggle-button")
        page.wait_for_selector("#stickers-panel", state="visible")
        assert "my own hook" in page.inner_text("#stickers-panel")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_the_scarecrow_is_drawn_beside_the_farm_and_can_be_hidden(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_selector("#mascot svg")
        assert "keeps watch" in page.inner_text("#mascot-caption")
        box = page.locator("#mascot svg").bounding_box()
        assert box["width"] > 20 and box["x"] >= 0 and box["x"] + box["width"] <= 360
        page.click("#mascot-toggle-button")
        page.click("#mascot-show-button")
        page.wait_for_selector("#mascot", state="hidden")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_the_weekly_recap_card_opens_and_saves_a_picture(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.evaluate(
            "pyodide.runPython('import __main__ as g; s = g.week_stats; s.update(week=5, watered=7, best_combo=4, new_auto=2, "
            "prev={\"week\": 4, \"watered\": 7, \"best_combo\": 4, \"new_auto\": 2, \"hardest\": \"\", \"hardest_misses\": 0}); g.render()')"
        )
        assert "(ready)" in page.inner_text("#recap-toggle-button")
        page.click("#recap-toggle-button")
        page.wait_for_selector("#recap-panel", state="visible")
        assert "Plots watered: 7" in page.inner_text("#recap-panel")
        with page.expect_download() as download:
            page.click("#recap-picture-button")
        assert download.value.suggested_filename == "le-champ-de-mots-recap.png"
        assert page.errors == []
        browser.close()


def test_hardcore_mode_makes_the_first_question_typed_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#hardcore-toggle-button")
        page.wait_for_selector("#hardcore-panel", state="visible")
        page.click("#hardcore-switch-button")
        assert page.get_attribute("#hardcore-switch-button", "aria-pressed") == "true"
        page.click("#hardcore-close-button")
        page.click("#water-next-button")
        page.wait_for_selector("#practice-answer-input", state="visible")
        assert page.locator("#practice-choices button").count() == 0
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_the_seasonal_strip_falls_normally_and_holds_still_under_reduced_motion(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.evaluate("window.studyToday = () => '2026-10-15'; pyodide.runPython('import __main__ as g; g.render()')")
        page.wait_for_selector("#season-strip", state="visible")
        assert "leaves are falling" in page.inner_text("#season-caption")
        name = "getComputedStyle(document.querySelector('.season-particle')).animationName"
        assert page.evaluate(name) == "season-fall"
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate(name) == "none"
        page.click("#seasons-toggle-button")
        page.click("#season-weather-button")
        assert page.locator(".season-particle").count() == 0
        page.click("#season-pick-off-button")
        page.wait_for_selector("#season-strip", state="hidden")
        assert page.errors == []
        browser.close()


def test_the_seasonal_strip_fits_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.evaluate("window.studyToday = () => '2026-12-23'; pyodide.runPython('import __main__ as g; g.render()')")
        page.wait_for_selector("#season-strip", state="visible")
        assert "little snow" in page.inner_text("#season-caption")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_a_mock_exam_runs_in_the_page_and_ends_with_a_result_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#mockexam-toggle-button")
        page.wait_for_selector("#mockexam-lo-select")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)  # the range selects (long week titles) must not widen the phone page
        page.evaluate("window.CHAMP_MINIGAMES_HELD = true")  # no tick can land before the full time is read
        page.click("#mockexam-start-1-11-button")
        page.wait_for_selector("#mockexam-time-line")
        assert page.inner_text("#mockexam-time-line") == "Time left: 15:00"
        page.evaluate("window.CHAMP_MINIGAMES_HELD = false")
        page.wait_for_function("document.querySelector('#mockexam-time-line').innerText !== 'Time left: 15:00'", timeout=5000)
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        page.click("#mockexam-finish-button")
        page.wait_for_selector("#mockexam-again-button")
        text = page.inner_text("#mockexam-panel")
        assert "Fix these three things" in text and "not a promise" in text
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_the_error_detective_finds_and_fixes_a_planted_mistake_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#detective-toggle-button")
        page.click("#detective-start-button")
        page.wait_for_selector(".detective-word")
        words = page.locator(".detective-word").count()
        assert words >= 3
        find = "pyodide.runPython('import __main__ as g; g.detective[\"challenge\"][\"index\"]')"
        index = page.evaluate(find)
        page.click(f"#detective-word-{index}")
        fixed = page.evaluate("pyodide.runPython('import __main__ as g; g.detective[\"challenge\"][\"fixed_word\"]')")
        page.locator("#detective-panel").get_by_role("button", name=fixed, exact=True).click()
        page.wait_for_selector("#detective-next-button")
        assert "Fixed." in page.inner_text("#detective-message")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_a_cloze_story_is_played_through_in_the_page_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#cloze-toggle-button")
        page.click("#cloze-open-famille-button")
        answers = ["père", "mère", "frère"]
        for gap, answer in enumerate(answers):
            assert f"Gap {gap + 1} of 3" in page.inner_text("#cloze-panel")
            page.locator("#cloze-panel").get_by_role("button", name=answer, exact=True).click()
        page.wait_for_selector("#cloze-list-button")
        assert "3 of 3 gaps right on the first try" in page.inner_text("#cloze-panel")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()


def test_the_conjugation_matrix_is_filled_checked_and_finished_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#matrix-toggle-button")
        page.click("#matrix-start-button")
        page.wait_for_selector(".matrix-input")
        assert page.locator(".matrix-input").count() == 9
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        for turn in range(9):
            field = page.locator(".matrix-input").first
            cell = field.get_attribute("id").split("-")
            expected = page.evaluate(
                f"pyodide.runPython('import __main__ as g; g.matrix[\"forms\"][{cell[3]}][{cell[2]}]')")
            field.fill(expected)
            if turn == 0:  # the faux-amis list can arrive from the network at any moment: typed text must stay
                page.evaluate("pyodide.runPython('import minigames; minigames.on_amis_loaded()')")
                assert page.input_value("#" + "-".join(cell)) == expected
            page.click("#matrix-check-button")
        page.wait_for_selector("#matrix-again-button")
        assert "Grid finished" in page.inner_text("#matrix-panel")
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        assert page.errors == []
        browser.close()
