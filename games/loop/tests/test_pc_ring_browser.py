"""The Desktop ring tools in a real browser (pc.html)."""
import pytest
from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def open_pc(p, base, width=1280, height=800):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#loop-plan-bar")
    page.evaluate("document.querySelectorAll('#tutorial-overlay').forEach((n) => n.remove())")
    return browser, page


def test_dragging_a_grip_plans_and_only_the_button_buys(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        grip = page.locator(".loop-grip--repair")
        grip.scroll_into_view_if_needed()
        box = grip.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y - 45, steps=4)
        page.mouse.up()
        assert grip.get_attribute("aria-valuenow") == "3"
        assert "Plan costs 60" in page.inner_text(".loop-plan-summary")
        assert page.inner_text("#repair-count") == "0" and page.inner_text("#funds-display") == "Funds: 300"
        grip.press("ArrowDown")
        assert grip.get_attribute("aria-valuenow") == "2"
        page.click("#loop-plan-buy")
        page.wait_for_function("document.getElementById('repair-count').innerText === '2'")
        page.wait_for_function("document.querySelector('.loop-grip--repair').getAttribute('aria-valuenow') === '0'")
        assert page.page_errors == []
        browser.close()


def test_shift_and_a_digit_applies_a_saved_split(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.locator(".loop-grip--reuse").press("ArrowUp")
        page.click("#loop-saved-splits summary")
        page.click('button[aria-label="Save split 2"]')
        page.click("#loop-saved-splits summary")
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("Shift+Digit2")
        page.wait_for_function("document.getElementById('reuse-count').innerText === '1'")
        assert page.inner_text("#repair-count") == "0" and page.inner_text("#funds-display") == "Funds: 275"
        assert page.page_errors == []
        browser.close()


def test_middle_click_buys_one_and_shift_click_buys_ten(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        node = page.locator("#loop-ring-node-repair")
        node.click(button="middle")
        page.wait_for_function("document.getElementById('repair-count').innerText === '1'")
        node.click(modifiers=["Shift"])
        page.wait_for_function("document.getElementById('repair-count').innerText === '11'")
        page.locator("#loop-ring-node-reuse").press("Enter")
        page.wait_for_function("document.getElementById('reuse-count').innerText === '1'")
        page.locator("#loop-ring-node-reuse").press("Space")
        page.wait_for_function("document.getElementById('reuse-count').innerText === '2'")
        assert page.inner_text("#cycle-display") == "Cycle 1"
        assert page.page_errors == []
        browser.close()


def test_alt_over_a_node_shows_a_ghost_and_buys_nothing(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        node = page.locator("#loop-ring-node-recycle")
        node.scroll_into_view_if_needed()
        node.hover()
        page.keyboard.down("Alt")
        page.wait_for_selector(".loop-ghost-card:visible")
        assert "0% → 10%" in page.inner_text(".loop-ghost-card")
        page.keyboard.up("Alt")
        assert not page.is_visible(".loop-ghost-card")
        assert page.inner_text("#recycle-count") == "0" and page.inner_text("#funds-display") == "Funds: 300"
        assert page.page_errors == []
        browser.close()


def test_the_wheel_zooms_the_trade_map_and_dragging_pans_it(base):
    view = "() => document.querySelector('#trade-visual-body svg').getAttribute('viewBox').split(' ').map(Number)"
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#trade-visual-toggle-button")
        page.wait_for_selector("#trade-visual-body svg")
        page.locator("#trade-visual-body").scroll_into_view_if_needed()
        box = page.locator("#trade-visual-body svg").bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.wheel(0, -300)
        page.wait_for_function("document.querySelector('#trade-visual-body svg').getAttribute('viewBox') !== '0 0 860 430'")
        zoomed = page.evaluate(view)
        assert zoomed[2] < 860
        page.mouse.down()
        page.mouse.move(box["x"] + 20, box["y"] + 20, steps=5)
        page.mouse.up()
        assert page.evaluate(view)[0] > zoomed[0]
        page.click("#loop-map-bar >> text=Fit")
        assert page.evaluate(view) == [0, 0, 860, 430]
        assert page.page_errors == []
        browser.close()


def test_right_clicking_a_goods_category_offers_four_jobs(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        chip = page.locator('.loop-chip[data-goods="clothing"]')
        chip.click(button="right")
        assert page.locator(".loop-pop-menu button").all_inner_texts() == [
            "Relabel as clothing", "Pin", "Show its chain", "Compare with last cycle"]
        page.click(".loop-pop-menu >> text=Show its chain")
        assert "a jacket" in page.inner_text(".loop-pop-card")
        page.keyboard.press("Escape")
        assert page.locator(".loop-pop").count() == 0 and not page.is_visible("#pc-menu-panel")
        chip.click(button="right")
        page.click(".loop-pop-menu >> text=Pin")
        assert page.locator(".loop-chip").first.get_attribute("data-goods") == "clothing"
        page.locator('.loop-chip[data-goods="furniture"]').click(button="right")
        page.click(".loop-pop-menu >> text=Relabel")
        page.wait_for_selector('.loop-chip[data-goods="furniture"][aria-pressed="true"]')
        page.locator('.loop-chip[data-goods="furniture"]').click(button="right")
        page.click(".loop-pop-menu >> text=Compare")
        assert "no record yet" in page.inner_text(".loop-pop-card") or "best score" in page.inner_text(".loop-pop-card")
        assert page.page_errors == []
        browser.close()


def open_from_menu(page, label):
    page.click("#pc-menu-button")
    page.click("#pc-menu-panel >> text=" + label)


def test_the_split_view_shows_diagram_and_table_with_a_movable_divider(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#advance-cycle-button")
        open_from_menu(page, "Split view")
        page.wait_for_selector("#loop-split-panel .loop-split-map svg")
        assert page.locator("#loop-split-panel tbody tr").count() == 2
        divider = page.locator(".loop-split-divider")
        divider.press("ArrowLeft")
        assert divider.get_attribute("aria-valuenow") == "53"
        box = divider.bounding_box()
        page.mouse.move(box["x"] + 4, box["y"] + 50)
        page.mouse.down()
        page.mouse.move(box["x"] - 160, box["y"] + 50, steps=4)
        page.mouse.up()
        assert int(divider.get_attribute("aria-valuenow")) < 45
        page.keyboard.press("Escape")
        assert not page.is_visible("#loop-split-panel")
        assert page.page_errors == []
        browser.close()


def test_the_goods_chips_sit_in_the_side_column(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        assert page.evaluate("document.getElementById('pc-side').contains(document.getElementById('loop-goods-box'))")
        browser.close()


def test_ctrl_z_and_ctrl_y_step_through_this_cycle(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#repair-invest-button")
        page.click("#reuse-invest-button")
        page.keyboard.press("Control+z")
        page.wait_for_function("document.getElementById('reuse-count').innerText === '0'")
        page.keyboard.press("Control+y")
        page.wait_for_function("document.getElementById('reuse-count').innerText === '1'")
        open_from_menu(page, "Undo history")
        page.click("#loop-history-panel >> text=Start of this cycle")
        page.wait_for_function("document.getElementById('repair-count').innerText === '0'")
        page.wait_for_function("document.querySelectorAll('#loop-history-panel .loop-history-undone').length === 2")
        assert page.page_errors == []
        browser.close()


def test_three_goals_of_your_own_stay_pinned(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        inputs = page.locator(".loop-goal-input")
        assert [inputs.nth(i).input_value() for i in range(3)] == ["40", "60", "80"]
        inputs.nth(0).fill("5")
        inputs.nth(0).press("Tab")
        page.click("#repair-invest-button")
        page.wait_for_function("document.querySelector('.loop-goal-state').textContent === '✓'")
        assert page.evaluate("document.getElementById('pc-side').contains(document.getElementById('loop-goal-bar'))")
        page.reload()
        page.wait_for_selector("#loop-goal-bar")
        assert page.locator(".loop-goal-input").nth(0).input_value() == "5"
        assert page.page_errors == []
        browser.close()


def test_f1_and_f2_switch_between_saved_window_layouts(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.keyboard.press("F1")
        assert "Nothing saved as Planning" in page.inner_text("#loop-layout-toast")
        open_from_menu(page, "Split view")
        page.wait_for_selector("#loop-split-panel:visible")
        page.click("#loop-split-panel >> xpath=.. >> .pc-window-close")
        open_from_menu(page, "Layouts")
        page.click('button[aria-label="Save this layout as Review"]')  # nothing open
        page.keyboard.press("Escape")
        open_from_menu(page, "Split view")
        page.evaluate("document.getElementById('loop-layout-panel-button').click()")
        page.click('button[aria-label="Save this layout as Planning"]')  # split view open
        page.keyboard.press("F2")
        page.wait_for_selector("#loop-split-panel", state="hidden")
        page.wait_for_selector("#loop-layout-panel", state="hidden")
        page.keyboard.press("F1")
        page.wait_for_selector("#loop-split-panel:visible")
        assert page.page_errors == []
        browser.close()
