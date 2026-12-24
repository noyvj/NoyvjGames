"""The Desktop page's extras: keys, undo, the strip, the gauge, hover cards, the wheel, dragging, the log and the catalogue."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def open_desk(p, base):
    browser, page = open_game(p, base)
    page.goto(base + "pc.html#play")
    page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
    return browser, page


def engage(page):
    page.click('[data-sector="s01"]')
    page.click("#engage-button")
    page.evaluate("document.activeElement.blur()")


def test_a_turn_from_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            page.keyboard.press("ArrowRight")
            assert page.evaluate("document.activeElement.dataset.slot") == "0"
            page.keyboard.press("Enter")
            assert page.get_attribute('#ring [data-slot="1"]', "data-module") == "laser"
            assert "1 of 2" in page.inner_text("#ring-help")
            page.keyboard.press("o")
            page.keyboard.press("Space")
            assert "Turns 1" in page.inner_text("#status-line")
            assert "Shield fires twice." in page.inner_text("#log-list")
            assert page.page_errors == []
        finally:
            browser.close()


def test_ctrl_z_takes_back_one_swap_at_a_time(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            order = "[...document.querySelectorAll('#ring .slot')].map(s => s.dataset.module)"
            start = page.evaluate(order)
            for key in ("2", "3", "3", "4"):
                page.keyboard.press(key)
            once_twice = page.evaluate(order)
            assert "0 of 2" in page.inner_text("#ring-help") and once_twice != start
            page.keyboard.press("Control+z")
            assert "1 of 2" in page.inner_text("#ring-help") and page.evaluate(order) != start
            page.keyboard.press("Control+z")
            assert "2 of 2" in page.inner_text("#ring-help") and page.evaluate(order) == start
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_next_three_strip_follows_every_swap(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            names = "[...document.querySelectorAll('#next-three li')].map(li => li.dataset.module)"
            assert page.evaluate(names) == ["laser", "shield", "laser"]
            page.keyboard.press("1")
            page.keyboard.press("2")
            assert page.evaluate(names) == ["shield", "laser", "laser"]
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_heat_gauge_marks_where_an_overclock_would_end(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            assert not page.is_visible("#heat-gauge")
            engage(page)
            assert page.is_visible("#heat-gauge") and page.inner_text("#gauge-now") == "0/10"
            assert page.get_attribute("#gauge-cells .ghost", "data-heat") == "4"
            page.keyboard.press("o")
            assert page.locator("#gauge-cells .coming").count() == 4
            assert page.page_errors == []
        finally:
            browser.close()


def test_pointing_at_an_intent_previews_the_damage(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            page.hover('#intents [data-intent="0"]')
            assert "This turn" in page.inner_text("#hover-card") and "Hull 32 to 26." in page.inner_text("#hover-card")
            page.keyboard.press("Escape")
            assert not page.is_visible("#hover-card")
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_module_card_names_its_neighbour_bonuses(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            page.hover('#ring [data-slot="4"]')
            text = page.inner_text("#hover-card")
            assert "Slot 5: Coolant" in text and "Boosted by the Amp" in text and "Fire it now:" in text
            page.mouse.move(5, 790)
            assert not page.is_visible("#hover-card")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_wheel_over_a_slot_cycles_owned_modules_between_fights(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            page.click('[data-sector="s01"]')
            slot = '#ring [data-slot="1"]'
            page.hover(slot)
            page.mouse.wheel(0, 120)
            page.wait_for_function("document.querySelector('#ring [data-slot=\\'1\\']').dataset.module !== 'shield'")
            first = page.get_attribute(slot, "data-module")
            assert page.is_visible("#hover-card")
            page.keyboard.press("2")
            page.keyboard.press("[")
            assert page.get_attribute(slot, "data-module") == "shield" and first != "shield"
            page.click("#engage-button")
            page.hover(slot)
            page.mouse.wheel(0, 120)
            page.wait_for_timeout(300)
            assert page.get_attribute(slot, "data-module") == "shield"
            assert page.page_errors == []
        finally:
            browser.close()


def drag_to(page, source, target, release=True):
    a = page.locator(source).bounding_box()
    b = page.locator(target).bounding_box()
    page.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2)
    page.mouse.down()
    page.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=8)
    if release:
        page.mouse.up()


def test_dragging_a_module_shows_the_effects_and_swaps(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            drag_to(page, '#ring [data-slot="0"]', '#ring [data-slot="1"]', release=False)
            assert "If you drop it here" in page.inner_text("#drop-info") and "Then firing:" in page.inner_text("#drop-info")
            assert page.locator("#ring .would-amp").count() == 1
            page.mouse.up()
            assert page.get_attribute('#ring [data-slot="1"]', "data-module") == "laser"
            assert "1 of 2" in page.inner_text("#ring-help") and not page.is_visible("#drop-info")
            assert page.locator("#ring .slot[aria-pressed='true']").count() == 0 and page.locator(".drag-ghost").count() == 0
            drag_to(page, '#ring [data-slot="0"]', '#ring [data-slot="3"]')            # not a neighbour: nothing happens
            assert "1 of 2" in page.inner_text("#ring-help")
            assert page.page_errors == []
        finally:
            browser.close()


def test_a_module_can_be_dragged_from_the_shelf_between_fights(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            page.click('[data-sector="s01"]')
            page.locator('#shelf [data-module="repair"]').scroll_into_view_if_needed()
            drag_to(page, '#shelf [data-module="repair"]', '#ring [data-slot="0"]')
            assert page.get_attribute('#ring [data-slot="0"]', "data-module") == "repair"
            assert page.page_errors == []
        finally:
            browser.close()


def test_pressing_a_log_line_rings_what_happened(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            engage(page)
            page.click("#fire-button")
            page.click('#log-list button:has-text("Enemy takes")')
            assert page.locator(".enemy-card.log-lit").count() == 1
            page.click('#log-list button:has-text("Laser fires")')
            assert page.locator(".enemy-card.log-lit").count() == 0 and page.locator("#ring [data-module='laser'].log-lit").count() == 2
            page.click('#log-list button:has-text("Laser fires")')
            assert page.locator(".log-lit").count() == 0
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_parts_catalogue_filters_and_shows_a_card(base):
    with sync_playwright() as p:
        browser, page = open_desk(p, base)
        try:
            page.click('[aria-label="Parts"]')
            assert page.locator("#catalogue-list .part").count() == 12
            assert "5 of 12 modules found" in page.inner_text("#catalogue-summary")
            page.select_option("#catalogue-show", "missing")
            assert page.locator("#catalogue-list .part").count() == 7
            page.click('[data-part="mirror"]')
            assert "Unlocked in Unlocks for 3 cores, after Scanner." in page.inner_text("#catalogue-detail")
            page.keyboard.press("Escape")
            assert not page.is_visible("#catalogue-panel")
            assert page.page_errors == []
        finally:
            browser.close()
