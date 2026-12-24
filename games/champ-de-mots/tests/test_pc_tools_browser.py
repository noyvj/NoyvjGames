"""The Desktop study tools (pc-*.js on pc.html), in a real browser: one Pyodide boot shared by the whole file."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, open_game  # noqa: E402


@pytest.fixture(scope="module")
def desk(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#farm .plot")
        page.wait_for_function("() => !!window.ChampPC && !!document.querySelector('#pc-side')")
        yield page
        browser.close()


@pytest.fixture
def page(desk):
    """The shared page with every window closed and nothing focused."""
    for _ in range(3):
        desk.evaluate("() => { document.querySelectorAll('.pc-window-frame:not([hidden]) .pc-window-close').forEach(b => b.click()); }")
    desk.evaluate("() => document.activeElement && document.activeElement.blur()")
    yield desk
    assert desk.errors == []


def focused(page):
    return page.evaluate("() => document.activeElement && document.activeElement.id")


def test_the_farm_is_walked_and_watered_from_the_keyboard(page):
    page.keyboard.press("ArrowRight")
    first = focused(page)
    assert first.startswith("plot-")
    page.keyboard.press("ArrowRight")
    second = focused(page)
    assert second.startswith("plot-") and second != first
    page.keyboard.press("ArrowDown")
    assert focused(page) not in (first, second)
    page.keyboard.press("ArrowUp")
    page.keyboard.press("Tab")
    assert focused(page).startswith("plot-")
    page.keyboard.press("Enter")
    page.wait_for_selector("#practice-panel", state="visible")
    page.wait_for_timeout(100)
    before = page.inner_text("#practice-context") + page.inner_text("#practice-prompt")
    if page.is_visible("#practice-answer-input"):
        page.keyboard.type("x")
        page.keyboard.press("Enter")
    else:
        page.keyboard.press("1")
    page.wait_for_selector("#practice-next-button", state="visible")
    page.wait_for_timeout(100)
    page.keyboard.press("Enter")
    page.wait_for_function("(b) => document.querySelector('#practice-context').innerText + document.querySelector('#practice-prompt').innerText !== b", arg=before)
    page.keyboard.press("Escape")
    page.wait_for_selector("#practice-panel", state="hidden")


def test_alt_and_a_letter_types_the_french_accent_and_repeats_cycle(page):
    page.click("#water-options-toggle-button")
    page.click("#water-opt-typed-button")
    page.wait_for_selector("#review-answer-input", state="visible")
    box = page.locator("#review-answer-input")
    box.fill("")
    box.focus()
    assert page.is_visible("#pc-alt-chart")
    page.keyboard.press("Alt+KeyE")
    assert box.input_value() == "é"
    page.keyboard.down("Alt")
    page.keyboard.press("KeyE")
    page.keyboard.press("KeyE")
    page.keyboard.up("Alt")
    assert box.input_value() == "éè"
    page.keyboard.press("Alt+Shift+KeyC")
    assert box.input_value() == "éèÇ"
    page.click("#review-close-button")


def test_pointing_at_a_plot_shows_its_history(page):
    cell = page.locator("#farm .plot").nth(40)
    cell.scroll_into_view_if_needed()
    cell.hover()
    page.wait_for_selector("#pc-plot-card", state="visible")
    text = page.inner_text("#pc-plot-card")
    assert "Stage" in text and "Next review" in text and "Last answers" in text
    plot = cell.get_attribute("id")[5:]
    page.evaluate("(id) => { window.ChampPC.py('desk_water', id); }", plot)
    page.wait_for_selector("#practice-panel", state="visible")
    if page.is_visible("#practice-answer-input"):
        page.fill("#practice-answer-input", "zzz")
        page.keyboard.press("Enter")
    else:
        page.locator("#practice-choices button").first.click()
    page.click("#practice-close-button")
    page.mouse.move(2, 2)
    cell.hover()
    page.wait_for_selector("#pc-plot-card", state="visible")
    text = page.inner_text("#pc-plot-card")
    assert "right" in text or "wrong" in text
    page.mouse.move(2, 2)
    page.wait_for_selector("#pc-plot-card", state="hidden")
    assert cell.get_attribute("title")


def test_right_click_menu_waters_notes_flags_and_shows_culture(page):
    cell = page.locator("#farm .plot").nth(12)
    cell.scroll_into_view_if_needed()
    cell.click(button="right")
    page.wait_for_selector("#pc-plot-menu", state="visible")
    assert page.locator("#pc-plot-menu [role=menuitem]").count() == 4
    page.click("#pc-plot-menu >> text=Add a note")
    page.fill("#pc-note-input", "my hook")
    page.keyboard.press("Enter")
    page.wait_for_selector("#pc-plot-menu", state="hidden")
    plot = cell.get_attribute("id")[5:]
    assert page.evaluate("(id) => window.ChampPC.json('desk_plot_card', id).note", plot) == "my hook"
    cell.click(button="right")
    page.click("#pc-plot-menu >> text=Flag a mistake")
    assert "Flag sent" in page.inner_text("#pc-plot-menu")
    page.click("#pc-plot-menu >> text=Show cultural note")
    assert "Cultural note" in page.inner_text("#pc-plot-menu")
    page.keyboard.press("Escape")
    page.wait_for_selector("#pc-plot-menu", state="hidden")
    assert page.is_hidden("#pc-menu-panel")
    cell.click(button="right")
    page.keyboard.press("Enter")
    page.wait_for_selector("#practice-panel", state="visible")


def desk_columns(page):
    return page.evaluate("() => [...document.querySelectorAll('.champ-desk-col')].map(c => "
                         "(c.querySelector('.champ-desk-body > div') || {}).id || null)")


def test_the_study_desk_holds_three_panels_drags_them_and_remembers(page):
    page.click("#pc-desk-button")
    page.wait_for_selector("#pc-desk", state="visible")
    assert desk_columns(page) == ["planner-panel", "phrasebook-panel", "dashboard-panel"]
    assert page.is_visible("#planner-date-input") and page.is_hidden("#pc-backdrop")
    page.drag_and_drop(".champ-desk-col[data-column='0'] .champ-desk-head h3", ".champ-desk-col[data-column='2']")
    assert desk_columns(page) == ["dashboard-panel", "phrasebook-panel", "planner-panel"]
    page.click("button[aria-label='Move Phrasebook left']")
    assert desk_columns(page)[0] == "phrasebook-panel"
    page.click("button[aria-label='Take Phrasebook off the desk']")
    assert desk_columns(page)[0] is None
    page.click(".champ-desk-chip")
    assert desk_columns(page)[0] == "phrasebook-panel"
    page.focus(".champ-desk-divider")
    page.keyboard.press("ArrowRight")
    saved = page.evaluate("() => JSON.parse(localStorage.getItem('champ-desk'))")
    assert saved["cols"][0] == "phrasebook" and saved["widths"][0] > 1
    page.keyboard.press("Escape")
    page.wait_for_selector("#pc-desk", state="hidden")
    assert page.is_hidden("#planner-panel") and page.is_hidden("#dashboard-panel") and page.is_hidden("#pc-backdrop")


def test_shift_f1_shows_the_keymap_and_types_a_letter(page):
    page.click("#water-options-toggle-button")
    page.click("#water-opt-typed-button")
    page.wait_for_selector("#review-answer-input", state="visible")
    page.fill("#review-answer-input", "")
    page.focus("#review-answer-input")
    page.keyboard.press("Shift+F1")
    page.wait_for_selector("#pc-keymap", state="visible")
    text = page.inner_text("#pc-keymap")
    assert "AZERTY" in text and "US-International" in text and "UK" in text
    page.click("#pc-keymap button[aria-label='Type œ']")
    page.wait_for_selector("#pc-keymap", state="hidden")
    assert page.input_value("#review-answer-input") == "œ"
    page.keyboard.press("Shift+F1")
    page.keyboard.press("Escape")
    page.wait_for_selector("#pc-keymap", state="hidden")
    assert page.is_visible("#review-answer-input")
    page.click("#review-close-button")


def test_ctrl_k_jumps_to_a_word_a_week_or_a_game(page):
    page.keyboard.press("Control+k")
    page.wait_for_selector("#pc-palette", state="visible")
    page.keyboard.type("universite")
    assert "université" in page.inner_text("#pc-palette-list")
    page.keyboard.press("Enter")
    page.wait_for_selector("#pc-palette", state="hidden")
    assert focused(page).startswith("plot-")
    page.keyboard.press("Control+k")
    page.keyboard.type("week 9")
    page.keyboard.press("Enter")
    assert page.evaluate("() => document.activeElement.closest('.row').id") == "row-9"
    page.keyboard.press("Control+k")
    page.keyboard.type("verb racer")
    page.keyboard.press("Enter")
    page.wait_for_selector("#racer-panel", state="visible")


def test_ctrl_f_searches_and_highlights_the_farm(page):
    page.keyboard.press("Control+f")
    page.wait_for_selector("#pc-search", state="visible")
    page.fill("#pc-search-input", "boulangerie")
    found = page.locator("#farm .plot.champ-match").count()
    assert found >= 1 and page.locator("#farm .plot.champ-dim").count() > 500
    page.click("#pc-search .champ-search-hit >> nth=0")
    assert focused(page).startswith("plot-")
    page.fill("#pc-search-input", "")
    page.select_option("#pc-search select[aria-label='Tag']", "grammar")
    assert "match" in page.inner_text("#pc-search .champ-search-count")
    page.keyboard.press("Escape")
    page.wait_for_selector("#pc-search", state="hidden")
    assert page.locator("#farm .plot.champ-dim").count() == 0


def test_the_phrasebook_is_split_into_a_list_and_a_detail_pane(page):
    page.evaluate("() => document.querySelector('#phrasebook-toggle-button').click()")
    page.wait_for_selector("#pc-words", state="visible")
    page.click("#pc-words >> text=Show all words")
    first = page.inner_text(".champ-words-detail h3")
    page.click(".champ-words-item >> nth=0")
    page.keyboard.press("ArrowDown")
    second = page.inner_text(".champ-words-detail h3")
    assert second != first
    page.click(".champ-words-detail >> text=Save to phrasebook")
    page.click("#pc-words >> text=Show my phrasebook")
    assert page.locator(".champ-words-item").count() == 1
    assert "Next review" in page.inner_text(".champ-words-detail")
    assert page.is_hidden("#phrasebook-list")


def test_the_side_clock_shows_words_due_and_a_ring_on_wide_screens(page):
    assert page.is_visible("#pc-clock")
    text = page.inner_text("#pc-clock")
    assert "due today" in text and "watered today" in text
    page.set_viewport_size({"width": 1024, "height": 800})
    page.wait_for_selector("#pc-clock", state="hidden")
    page.set_viewport_size({"width": 1440, "height": 900})
