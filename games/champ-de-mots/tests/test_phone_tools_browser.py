"""The phone layout tools (mo-*.js on index.html at a phone size), in a real browser: one boot for the whole file."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY  # noqa: E402


@pytest.fixture(scope="module")
def phone(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 320, "height": 640}, has_touch=True, is_mobile=True,
                                      service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        context.add_init_script("try { localStorage.setItem('champ-de-mots-visual-style', 'highdef'); } catch (e) {}")
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("() => !!window.ChampUI && !!document.querySelector('#farm .plot')")
        page.wait_for_timeout(500)
        yield page
        browser.close()


@pytest.fixture
def page(phone):
    phone.evaluate("() => { ['practice-close-button', 'review-close-button'].forEach(id => { const b = document.getElementById(id); if (b.offsetParent) b.click(); }); }")
    yield phone
    assert phone.errors == []
    assert phone.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")


def box(page, selector):
    return page.locator(selector).bounding_box()


def test_watering_is_a_full_screen_card_with_the_answers_at_the_bottom(page):
    assert page.evaluate("() => document.documentElement.classList.contains('champ-phone')")
    page.evaluate("() => document.getElementById('water-next-button').click()")
    page.wait_for_selector("#practice-panel", state="visible")
    card = box(page, "#practice-panel")
    assert card["x"] == 0 and card["y"] == 0 and card["width"] == 320 and card["height"] >= 580
    if page.is_visible("#practice-answer-input"):
        assert box(page, "#accent-bar-practice")["y"] > 300
        assert box(page, "#accent-bar-practice .accent-key >> nth=0")["height"] >= 44
    else:
        last = box(page, "#practice-choices button >> nth=-1")
        assert last["y"] + last["height"] > 420 and last["height"] >= 48
    page.click("#practice-close-button")
    page.wait_for_selector("#practice-panel", state="hidden")


def swipe(page, selector, dx):
    page.locator(selector).scroll_into_view_if_needed()
    at = box(page, selector)
    x, y = at["x"] + at["width"] / 2, at["y"] + at["height"] / 2
    session = page.context.new_cdp_session(page)
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for step in range(1, 7):
        session.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * step / 6, "y": y}]})
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    session.detach()


def test_a_swipe_to_the_right_on_a_plot_waters_it(page):
    swipe(page, "#farm .plot >> nth=3", 90)
    page.wait_for_selector("#practice-panel", state="visible")
    assert "ALPHABET" in page.inner_text("#practice-context").upper()
    page.click("#practice-close-button")
    swipe(page, "#farm .plot >> nth=3", -90)
    page.wait_for_timeout(300)
    assert page.is_hidden("#practice-panel")


def test_typing_shows_a_done_key_and_fits_the_card_to_the_visible_screen(page):
    page.evaluate("() => { document.getElementById('water-options-toggle-button').click(); document.getElementById('water-opt-typed-button').click(); }")
    page.wait_for_selector("#review-answer-input", state="visible")
    page.click("#review-answer-input")
    page.wait_for_selector("#champ-done-button", state="visible")
    assert page.get_attribute("#review-answer-input", "enterkeyhint") == "go"
    page.set_viewport_size({"width": 320, "height": 360})  # what a keyboard leaves
    page.wait_for_timeout(500)
    card, field = box(page, "#review-panel"), box(page, "#review-answer-input")
    assert card["height"] <= 360 and 0 <= field["y"] and field["y"] + field["height"] <= 360
    page.click("#champ-done-button")
    page.wait_for_selector("#champ-done-button", state="hidden")
    assert page.evaluate("() => document.activeElement.id") != "review-answer-input"
    page.set_viewport_size({"width": 320, "height": 640})
    page.click("#review-close-button")


def test_the_bottom_tab_bar_moves_round_the_app(page):
    assert page.locator("#champ-tabs .champ-tab").count() == 4
    page.click("#champ-tabs [data-tab=study]")
    page.wait_for_selector("#champ-sheet", state="visible")
    page.click("#champ-sheet [data-for=planner-toggle-button]")
    page.wait_for_selector("#planner-panel", state="visible")
    assert page.is_hidden("#champ-sheet") and page.is_visible("#champ-tabs")
    page.click("#champ-tabs [data-tab=me]")
    page.click("#champ-sheet [data-for=dashboard-toggle-button]")
    page.wait_for_selector("#dashboard-panel", state="visible")
    assert page.is_hidden("#planner-panel")
    page.click("#champ-tabs [data-tab=farm]")
    page.wait_for_selector("#dashboard-panel", state="hidden")
    page.click("#champ-tabs [data-tab=study]")
    page.click("#champ-sheet [data-for=water-next-button]")
    page.wait_for_selector("#practice-panel", state="visible")
    card, bar = box(page, "#practice-panel"), box(page, "#champ-tabs")
    assert abs(card["y"] + card["height"] - bar["y"]) <= 1 and bar["y"] + bar["height"] == 640
    page.click("#champ-tabs [data-tab=farm]")
    page.wait_for_selector("#practice-panel", state="hidden")


def test_the_home_card_shows_today_before_and_after_the_farm_loads(page, base):
    stored = page.evaluate("() => JSON.parse(localStorage.getItem('champ-home-summary'))")
    assert stored["total"] > 1000 and "due" in stored  # written once the farm was up
    fresh = page.context.new_page()
    fresh.route("**/pyodide.js", lambda route: route.abort())  # the farm never loads: the card still shows
    fresh.add_init_script("localStorage.setItem('champ-home-summary', JSON.stringify({due: 7, known: 42, exam_date: '2099-01-01'}))")
    fresh.goto(base + "index.html")
    fresh.wait_for_selector("#champ-home", state="visible")
    text = fresh.inner_text("#champ-home")
    assert "7" in text and "42" in text and "days to the exam" in text and "last visit" in text
    fresh.click("#champ-home >> text=Hide")
    assert fresh.locator("#champ-home").count() == 0
    fresh.close()


def test_the_five_minute_set_button_runs_ten_words_and_shows_a_summary(page):
    page.click("#champ-tabs [data-tab=study]")
    page.click("#champ-sheet >> text=Five-minute set")
    page.wait_for_selector("#practice-panel", state="visible")
    for _ in range(10):
        if page.is_visible("#practice-answer-input"):
            page.fill("#practice-answer-input", "x")
            page.click("#practice-submit-button")
        else:
            page.click("#practice-choices button >> nth=0")
        page.click("#practice-next-button")
    page.wait_for_selector("#champ-five-summary", state="visible")
    assert "of 10 right" in page.inner_text("#champ-five-summary")
    page.click("#champ-five-summary >> text=Done")
    page.wait_for_selector("#champ-five-summary", state="hidden")


def test_the_games_tab_is_a_lobby_of_large_cards_with_best_scores(page):
    page.click("#champ-tabs [data-tab=games]")
    cards = page.locator("#champ-sheet .champ-game-card")
    assert cards.count() == 18
    assert cards.nth(0).bounding_box()["height"] >= 80 and cards.nth(0).bounding_box()["width"] > 270
    page.click("#champ-tabs [data-tab=farm]")
    page.evaluate("() => { document.getElementById('blitz-score-display').innerText = 'Score: 240'; }")
    page.wait_for_timeout(50)
    page.click("#champ-tabs [data-tab=games]")
    assert "Best score: 240" in page.inner_text("#champ-sheet [data-for=blitz-toggle-button]")
    page.click("#champ-sheet [data-for=pairs-toggle-button]")
    page.wait_for_selector("#pairs-panel", state="visible")
    page.click("#champ-tabs [data-tab=farm]")
    page.wait_for_selector("#pairs-panel", state="hidden")


def test_the_offline_set_is_saved_studied_and_counted(page, base):
    page.click("#champ-tabs [data-tab=study]")
    page.click("#champ-sheet >> text=Offline set")
    page.wait_for_selector("#champ-offline", state="visible")
    page.click("#champ-offline >> text=Save this week for offline")
    assert "saved on this device" in page.inner_text("#champ-offline")
    stored = page.evaluate("() => JSON.parse(localStorage.getItem('champ-offline-set'))")
    assert len(stored["words"]) >= 10
    page.click("#champ-offline .champ-offline-close")
    before = page.evaluate("() => JSON.parse(window.pyodide.globals.get('desk_ledger')()).offlineset[1]")
    fresh = page.context.new_page()
    fresh.route("**/pyodide.js", lambda route: route.abort())  # no farm: the set still works
    fresh.goto(base + "index.html")
    fresh.click("#champ-home >> text=Study offline set")
    fresh.click("#champ-offline >> text=Quiz me")
    fresh.click("#champ-offline .champ-offline-choice >> nth=0")
    assert fresh.inner_text("#champ-offline .champ-offline-feedback")
    fresh.close()
    page.click("#champ-tabs [data-tab=study]")
    page.click("#champ-sheet >> text=Offline set")  # the queued answer is counted when the set is opened
    after = page.evaluate("() => JSON.parse(window.pyodide.globals.get('desk_ledger')()).offlineset[1]")
    assert after == before + 1
    page.click("#champ-offline .champ-offline-close")


def test_night_study_dims_the_farm_and_shows_one_big_question(page):
    page.click("#champ-tabs [data-tab=me]")
    page.click("#champ-sheet >> text=Night study")
    page.wait_for_selector("#practice-panel", state="visible")
    assert page.evaluate("() => document.documentElement.classList.contains('champ-night')")
    size = page.evaluate("() => parseFloat(getComputedStyle(document.getElementById('practice-prompt')).fontSize)")
    assert size >= 30 and page.is_hidden("#champ-tabs") and page.is_hidden("#practice-confidence")
    page.click("#practice-close-button")
    assert "brightness" in page.evaluate("() => getComputedStyle(document.getElementById('game')).filter")
    page.click("#champ-night-chip")
    assert page.evaluate("() => !document.documentElement.classList.contains('champ-night')")


def test_landscape_typing_keeps_question_box_and_accents_together(page):
    page.set_viewport_size({"width": 640, "height": 320})
    page.wait_for_timeout(300)
    page.evaluate("() => { document.getElementById('water-options-toggle-button').click(); document.getElementById('water-opt-typed-button').click(); }")
    page.wait_for_selector("#review-answer-input", state="visible")
    prompt, field = box(page, "#review-prompt"), box(page, "#review-answer-input")
    bar, check = box(page, "#accent-bar-review"), box(page, "#review-submit-button")
    assert prompt["y"] < field["y"] < bar["y"] and bar["y"] + bar["height"] <= 320
    assert abs(field["y"] - check["y"]) < 12  # the box and Check share one row
    assert bar["height"] < 60  # one row of accent keys
    page.click("#review-close-button")
    page.set_viewport_size({"width": 320, "height": 640})


def test_gender_garden_sorts_a_noun_by_tapping_a_bed(page):
    page.click("#champ-tabs [data-tab=games]")
    page.click("#champ-sheet [data-for=gg-toggle-button]")
    page.wait_for_selector("#gg-panel", state="visible")
    page.click("#gg-start-button")
    assert box(page, "#gg-le-button")["height"] >= 44
    page.click("#gg-la-button")
    assert page.inner_text("#gg-feedback")
    page.click("#champ-tabs [data-tab=games]")
    page.click("#champ-tabs [data-tab=farm]")
    page.wait_for_selector("#gg-panel", state="hidden")


def test_tutorial_remix_takes_a_round_by_tapping_and_typing(page):
    page.click("#champ-tabs [data-tab=games]")
    page.click("#champ-sheet [data-for=remix-toggle-button]")
    page.click("#remix-start-button")
    for _ in range(40):
        if page.locator("#remix-again-button").count():
            break
        if page.locator("#remix-input").count():
            page.fill("#remix-input", "Tu")
            page.click("#remix-panel .accent-key >> nth=0")
            assert page.input_value("#remix-input") == "Tué"
            page.press("#remix-input", "Enter")
        elif page.locator("#remix-option-0").count():
            page.click("#remix-option-0")
        else:
            french = page.locator("#remix-panel [id^=remix-fr-]:not([disabled])")
            french.first.click()
            for index in range(4):
                english = page.locator(f"#remix-en-{index}")
                if english.is_enabled():
                    english.click()
                    if page.locator(f"#remix-en-{index}").count() == 0 or page.locator(f"#remix-en-{index}").is_disabled():
                        break
    assert page.locator("#remix-again-button").count() == 1
    page.click("#champ-tabs [data-tab=farm]")
    page.click("#champ-tabs [data-tab=farm]")


def test_the_floating_home_card_goes_away_at_the_first_touch_elsewhere(page, base):
    fresh = page.context.new_page()
    fresh.goto(base + "index.html#play")
    fresh.wait_for_selector("#champ-home", state="visible", timeout=90000)
    fresh.wait_for_selector("#champ-tabs", state="visible", timeout=90000)
    fresh.click("#champ-tabs [data-tab=study]")
    assert fresh.locator("#champ-home").count() == 0
    fresh.close()


def test_pronoun_pinball_fits_a_phone_and_takes_a_shot(page):
    page.click("#champ-tabs [data-tab=games]")
    page.click("#champ-sheet [data-for=pinball-toggle-button]")
    page.click("#pinball-start-button")
    slot = box(page, "#pinball-lui-button")
    assert slot["height"] >= 44 and slot["width"] >= 30
    page.click("#pinball-lui-button")
    assert page.inner_text("#pinball-feedback")
    page.click("#champ-tabs [data-tab=farm]")
    page.click("#champ-tabs [data-tab=farm]")


def test_the_semester_map_shows_a_town_for_each_week(page):
    page.click("#champ-tabs [data-tab=games]")
    page.click("#champ-sheet [data-for=semmap-toggle-button]")
    assert page.locator("#semmap-panel .semmap-town").count() == 23
    town = box(page, "#semmap-town-1")
    assert town["height"] >= 44 and town["width"] >= 44
    page.click("#semmap-town-1")
    page.wait_for_selector("#semmap-card", state="visible")
    page.click("#champ-tabs [data-tab=farm]")
    page.click("#champ-tabs [data-tab=farm]")


def test_the_close_button_stays_at_the_top_when_the_card_scrolls(page):
    # QA-2: the panel's backdrop-filter made the fixed Close button scroll away with a long question
    page.locator("#water-next-button").dispatch_event("click")
    page.wait_for_selector("#practice-panel", state="visible")
    page.set_viewport_size({"width": 320, "height": 420})
    try:
        before = box(page, "#practice-close-button")["y"]
        moved = page.evaluate("() => { const c = document.getElementById('practice-panel'); c.scrollTop = 300; return c.scrollTop; }")
        assert moved > 0 and abs(box(page, "#practice-close-button")["y"] - before) < 2
    finally:
        page.set_viewport_size({"width": 320, "height": 640})
