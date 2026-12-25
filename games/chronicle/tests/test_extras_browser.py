"""The Desktop and phone extras, driven on the real page."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

SOLVE = """() => {
  const A = window.ChronicleApp;
  for (let n = 0; n < 12 && A.view.puzzle.status === 'playing'; n++) {
    const ids = Object.keys(A.view.puzzle.cards);
    const open = A.view.puzzle.slots.filter(s => !s.locked);
    const locked = A.view.puzzle.slots.filter(s => s.locked).map(s => s.card);
    const free = ids.filter(i => !locked.includes(i));
    const shift = n % free.length;
    open.forEach((s, i) => A.act({action: 'place', event: free[(i + shift) % free.length], slot: s.index}));
    A.act({action: 'check'});
  }
}"""


def start(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.wait_for_selector("#tray .card")
    return browser, page


def test_the_lanes_show_what_was_found_and_reorder_by_button(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.evaluate(SOLVE)
        page.click("#lanes-toggle-button")
        assert page.locator("#lanes-body .lane-card").count() >= 3
        assert page.locator("#lanes-body .lane-main").count() == 1
        assert page.page_errors == []
        browser.close()


def test_hover_card_gives_publishers_only_until_a_moment_is_found(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.hover("#tray .card >> nth=0")
        page.wait_for_selector("#hover-card:not([hidden])")
        assert page.locator("#hover-card a").count() == 0 and page.locator("#hover-card li").count() >= 2
        page.keyboard.press("Escape")
        page.evaluate(SOLVE)
        page.click("#lanes-toggle-button")
        page.locator("#lanes-body .lane-card").first.focus()
        page.keyboard.press("i")
        assert page.locator("#hover-card a").count() >= 3
        assert page.page_errors == []
        browser.close()


def web_page(p, base):
    browser, page = start(p, base)
    for _ in range(14):
        page.evaluate(SOLVE)
        page.evaluate("window.ChronicleApp.act({action: 'next'})")
        page.evaluate("""() => { const A = window.ChronicleApp;
          const s = A.view.sections.find(s => s.unlocked && !s.cleared);
          if (s && s.id !== A.view.puzzle.section) A.act({action: 'start', section: s.id}); }""")
    page.evaluate("window.ChronicleApp.act({action: 'mode', mode: 'web'})")
    page.wait_for_selector("#web-cards .web-card")
    return browser, page


def test_the_cause_web_is_a_canvas_where_cards_move_and_a_dragged_handle_draws_a_thread(base):
    with sync_playwright() as p:
        browser, page = web_page(p, base)
        assert page.locator("#web-cards.web-canvas .thread-handle").count() >= 3
        card = page.locator("#web-cards .web-card").first
        card.scroll_into_view_if_needed()
        before = card.bounding_box()
        page.mouse.move(before["x"] + 60, before["y"] + 30)
        page.mouse.down()
        page.mouse.move(before["x"] + 90, before["y"] + 130, steps=5)
        page.mouse.up()
        after = page.locator("#web-cards .web-card").first.bounding_box()
        assert after["y"] > before["y"] + 50
        assert page.locator("#web-cards .web-card[aria-pressed='true']").count() == 0
        page.locator("#web-cards .web-card").first.focus()
        page.keyboard.press("Shift+ArrowRight")
        assert page.locator("#web-cards .web-card").first.bounding_box()["x"] > after["x"]
        h = page.locator("#web-cards .thread-handle").first.bounding_box()
        t = page.locator("#web-cards .web-card").nth(1).bounding_box()
        page.mouse.move(h["x"] + 10, h["y"] + 10)
        page.mouse.down()
        page.mouse.move(t["x"] + 40, t["y"] + 40, steps=8)
        page.mouse.up()
        assert page.locator(".canvas-threads .thread-line").count() == 1
        page.click("#web-view-button")
        assert page.locator("#web-cards.web-canvas").count() == 0
        assert page.page_errors == []
        browser.close()


def test_right_click_on_a_claim_opens_sources_note_and_report(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.evaluate(SOLVE)
        claim = page.locator("#result-body .claim").first
        claim.locator(".conf").click(button="right")
        assert page.locator("#claim-menu [role=menuitem]").all_inner_texts() == ["Show sources", "Add note", "Report a problem"]
        page.keyboard.press("Enter")
        assert claim.locator("details.sources").get_attribute("open") is not None
        claim.locator(".conf").click(button="right")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        page.fill("#note-text", "Compare the two libraries")
        page.click("#note-save-button")
        assert page.evaluate("window.ChronicleApp.view.notes[0].text") == "Compare the two libraries"
        claim.locator(".conf").click(button="right")
        page.click("#claim-menu >> text=Report a problem")
        assert page.locator("#report-dialog[open]").count() == 1
        assert page.page_errors == []
        browser.close()


def test_two_passages_side_by_side_take_highlights_by_selection_and_by_phrase(base):
    with sync_playwright() as p:
        browser, page = web_page(p, base)
        page.evaluate("window.ChronicleApp.act({action: 'mode', mode: 'account'})")
        page.click("#compare-button")
        assert page.locator("#compare-view .compare-scroll").count() == 2
        page.evaluate("""() => { const t = document.querySelector('#compare-view .compare-text').firstChild;
          const r = document.createRange(); r.setStart(t, 0); r.setEnd(t, 8);
          getSelection().removeAllRanges(); getSelection().addRange(r); }""")
        page.click("#compare-view >> text=Highlight selected words")
        assert page.locator("#compare-view mark.hl").count() == 1
        right = page.locator("#compare-view .compare-col").nth(1)
        word = right.locator(".compare-text").inner_text().split()[2]
        right.locator("input").fill(word)
        right.locator("input").press("Enter")
        assert page.locator("#compare-view mark.hl").count() == 2
        page.locator("#compare-view mark.hl").first.focus()
        page.keyboard.press("Delete")
        assert page.locator("#compare-view mark.hl").count() == 1
        assert page.page_errors == []
        browser.close()


def test_arrow_keys_carry_a_card_along_the_timeline_and_enter_places_it(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        title = page.inner_text("#tray .card >> nth=0")
        page.locator("#tray .card").first.focus()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.activeElement.getAttribute('data-slot')") == "1"
        page.keyboard.press("Enter")
        assert page.inner_text("#slots .slot[data-slot='1'] .slot-card") == title
        assert page.page_errors == []
        browser.close()


def test_the_notes_window_docks_groups_by_set_and_exports_text(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.click("#notes-toggle-button")
        assert page.locator("#notes-panel.docked").count() == 1
        page.fill("#notes-input", "Dates to remember")
        page.click("#notes-add-button")
        assert "Dates to remember" in page.inner_text("#notes-list")
        with page.expect_download() as info:
            page.click("#notes-export-button")
        text = open(info.value.path(), encoding="utf-8").read()
        assert "Dates to remember" in text and "American presidents" in text
        page.click("#notes-list button")
        assert "No notes yet" in page.inner_text("#notes-list")
        assert page.page_errors == []
        browser.close()


def test_ctrl_k_finds_a_moment_and_opens_it_in_the_archive(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.evaluate(SOLVE)
        title = page.inner_text("#result-body h3 >> nth=0").split("New in archive")[0].strip()
        page.keyboard.press("Control+k")
        page.fill("#palette-input", title[:6])
        assert page.locator("#palette-list [role=option]").count() >= 1
        page.keyboard.press("Enter")
        page.wait_for_selector("#archive-body .arch-detail")
        assert page.locator("#palette-dialog[open]").count() == 0
        assert page.page_errors == []
        browser.close()


def test_the_set_shelf_shows_a_ring_and_counts_on_pointing(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        card = page.locator("#set-grid .shelf-card").first
        assert card.locator("svg.ring circle").count() == 2
        assert "claims" in card.get_attribute("title") and "sources" in card.get_attribute("title")
        card.hover()
        assert card.locator(".shelf-counts").is_visible()
        assert page.page_errors == []
        browser.close()


def test_printing_lays_out_the_found_timeline_as_a_poster(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.evaluate(SOLVE)
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        page.emulate_media(media="print")
        assert page.locator("#poster li").count() >= 3
        assert page.locator("#poster").is_visible() and not page.locator("#game").is_visible()
        page.emulate_media(media="screen")
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        assert page.locator("#game").is_visible() and page.page_errors == []
        browser.close()


def phone(p, base, width=375, height=740):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True,
                              service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_selector("#tray .card", timeout=90000)
    page.evaluate("document.querySelectorAll('.tutorial-overlay, .gt-overlay').forEach(n => n.remove())")
    return browser, page


def test_on_a_phone_the_timeline_runs_down_and_an_empty_place_opens_a_card_tray(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        boxes = [page.locator("#slots .slot").nth(i).bounding_box() for i in range(2)]
        assert boxes[1]["y"] > boxes[0]["y"] + 30 and abs(boxes[1]["x"] - boxes[0]["x"]) < 2
        page.tap("#slots .slot[data-slot='1']")
        title = page.inner_text("#sheet-body .card >> nth=0")
        page.tap("#sheet-body .card >> nth=0")
        assert page.inner_text("#slots .slot[data-slot='1'] .slot-card") == title
        assert page.locator("#sheet-dialog[open]").count() == 0
        assert page.page_errors == []
        browser.close()


def test_on_a_phone_two_taps_link_two_moments_with_a_bar_that_says_so(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        for _ in range(14):
            page.evaluate(SOLVE)
            page.evaluate("""() => { const A = window.ChronicleApp; A.act({action: 'next'});
              const s = A.view.sections.find(s => s.unlocked && !s.cleared);
              if (s && s.id !== A.view.puzzle.section) A.act({action: 'start', section: s.id}); }""")
        page.evaluate("window.ChronicleApp.act({action: 'mode', mode: 'web'})")
        page.tap("#web-cards .web-card >> nth=0")
        assert "Now tap" in page.inner_text("#link-bar")
        page.tap("#link-cancel-button")
        assert page.locator("#link-bar").is_hidden()
        page.tap("#web-cards .web-card >> nth=0")
        page.tap("#web-cards .web-card >> nth=1")
        assert page.locator("#web-threads li.thread").count() >= 1
        assert page.locator("#link-bar").is_visible()
        assert page.page_errors == []
        browser.close()


def to_myth(page):
    for _ in range(14):
        page.evaluate(SOLVE)
        page.evaluate("""() => { const A = window.ChronicleApp; A.act({action: 'next'});
          const s = A.view.sections.find(s => s.unlocked && !s.cleared);
          if (s && s.id !== A.view.puzzle.section) A.act({action: 'start', section: s.id}); }""")
    page.evaluate("window.ChronicleApp.act({action: 'mode', mode: 'myth'})")
    page.wait_for_selector("#myth-cards .myth-card")


def swipe(page, dx, dy):
    page.evaluate("""([dx, dy]) => { const c = document.querySelector('.swipe-card'); const r = c.getBoundingClientRect();
      const x = r.x + r.width / 2, y = r.y + r.height / 2;
      const ev = (t, a, b) => c.dispatchEvent(new PointerEvent(t, {clientX: a, clientY: b, pointerId: 7, bubbles: true}));
      ev('pointerdown', x, y); ev('pointermove', x + dx, y + dy); ev('pointerup', x + dx, y + dy); }""", [dx, dy])


def test_on_a_phone_statements_are_sorted_by_swiping_or_by_button_and_check_still_decides(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        to_myth(page)
        page.tap("#swipe-sort-button")
        swipe(page, 150, 0)
        swipe(page, 0, -150)
        swipe(page, 10, 5)
        bins = page.evaluate("window.ChronicleApp.view.myth.claims.map(c => c.bin)")
        assert bins[0] == "documented" and bins[1] == "disputed" and bins[2] is None
        page.tap("#sheet-body [data-swipe-bin='traditional-but-doubtful']")
        assert page.evaluate("window.ChronicleApp.view.myth.claims[2].bin") == "traditional-but-doubtful"
        assert page.evaluate("window.ChronicleApp.view.myth.checks") == 0
        assert page.page_errors == []
        browser.close()


def hold(page, selector, ms=700):
    page.evaluate("""([sel, ms]) => new Promise(done => { const n = document.querySelector(sel); n.scrollIntoView({block: 'center'});
      const r = n.getBoundingClientRect(); const x = r.x + 6, y = r.y + 6;
      const ev = t => n.dispatchEvent(new PointerEvent(t, {clientX: x, clientY: y, pointerType: 'touch', pointerId: 9, bubbles: true}));
      ev('pointerdown'); setTimeout(() => { ev('pointerup'); n.dispatchEvent(new MouseEvent('click', {bubbles: true})); done(); }, ms); })""",
                  [selector, ms])


def test_on_a_phone_holding_a_claim_opens_its_three_sources(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        page.evaluate(SOLVE)
        hold(page, "#result-body .claim p")
        assert page.locator("#sheet-dialog[open] li").count() >= 3
        page.tap("#sheet-close-button")
        hold(page, "#result-body .claim p", ms=120)
        assert page.locator("#sheet-dialog[open]").count() == 0
        assert page.page_errors == []
        browser.close()


def test_on_a_phone_the_timeline_so_far_has_a_century_ruler_that_jumps(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, height=500)
        for _ in range(10):
            page.evaluate(SOLVE)
            page.evaluate("""() => { const A = window.ChronicleApp; A.act({action: 'next'});
              const s = A.view.sections.find(s => s.unlocked && !s.cleared);
              if (s && s.id !== A.view.puzzle.section) A.act({action: 'start', section: s.id}); }""")
        page.tap("#lanes-toggle-button")
        assert page.locator(".time-column li").count() >= 10
        marks = page.locator(".ruler-mark").count()
        assert marks >= 3
        page.locator(".ruler-thumb").focus()
        page.keyboard.press("End")
        assert page.locator(".ruler-thumb").get_attribute("aria-valuenow") == str(marks)
        assert page.evaluate("document.querySelector('.time-column').scrollTop") > 50
        assert page.page_errors == []
        browser.close()


def test_reading_mode_makes_claims_larger_and_is_remembered(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        page.evaluate(SOLVE)
        size = "parseFloat(getComputedStyle(document.querySelector('#result-body .claim p')).fontSize)"
        before = page.evaluate(size)
        page.tap("#reading-toggle-button")
        assert page.evaluate(size) > before * 1.15
        page.reload()
        page.wait_for_selector("#tray .card, #result-body .claim", timeout=90000)
        assert page.evaluate("document.documentElement.getAttribute('data-reading')") == "true"
        assert page.page_errors == []
        browser.close()


def test_on_a_phone_a_double_tap_shows_a_card_large_and_another_goes_back(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        title = page.inner_text("#tray .card >> nth=0")
        page.tap("#tray .card >> nth=0")
        page.tap("#tray .card >> nth=0")
        page.wait_for_selector("#zoom-dialog[open]")
        assert page.inner_text("#zoom-text") == title
        assert page.locator("#tray .card[aria-pressed='true']").count() == 0
        page.tap("#zoom-text")
        page.tap("#zoom-text")
        assert page.locator("#zoom-dialog[open]").count() == 0
        page.locator("#tray .card").first.focus()
        page.keyboard.press("z")
        assert page.locator("#zoom-dialog[open]").count() == 1
        page.keyboard.press("z")
        assert page.locator("#zoom-dialog[open]").count() == 0
        assert page.page_errors == []
        browser.close()


def test_a_set_saved_for_offline_opens_again_with_no_connection(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 375, "height": 740}, has_touch=True, is_mobile=True)
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        page.goto(base + "index.html#play")
        page.wait_for_selector("#tray .card", timeout=90000)
        page.tap("#offline-button")
        page.wait_for_function("document.getElementById('offline-message').textContent.startsWith('Saved.')", timeout=120000)
        ctx.set_offline(True)
        again = ctx.new_page()
        errors = []
        again.on("pageerror", lambda e: errors.append(str(e)))
        again.goto(base + "index.html#play")
        again.wait_for_function("window.ChronicleApp && window.ChronicleApp.isReady && window.ChronicleApp.isReady()", timeout=90000)
        assert again.locator("#tray .card, #result-body .claim").count() > 0 and errors == []
        browser.close()


def test_on_a_phone_a_long_press_bookmarks_a_card_and_the_tab_names_its_set(base):
    with sync_playwright() as p:
        browser, page = phone(p, base)
        title = page.inner_text("#tray .card >> nth=0")
        hold(page, "#tray .card")
        page.tap("#pins-toggle-button")
        assert title in page.inner_text("#pins-list") and "American presidents" in page.inner_text("#pins-list")
        assert page.locator("#tray .card[aria-pressed='true']").count() == 0
        page.locator("#tray .card").first.focus()
        page.keyboard.press("b")
        assert "No bookmarks yet" in page.inner_text("#pins-list")
        assert page.page_errors == []
        browser.close()


def test_a_phone_held_sideways_shows_two_passages_side_by_side(base):
    with sync_playwright() as p:
        browser, page = phone(p, base, width=740, height=375)
        to_myth(page)
        page.evaluate("window.ChronicleApp.act({action: 'mode', mode: 'account'})")
        cols = [page.locator("#compare-view .compare-col").nth(i).bounding_box() for i in range(2)]
        assert abs(cols[0]["y"] - cols[1]["y"]) < 2 and cols[1]["x"] > cols[0]["x"] + 200
        page.set_viewport_size({"width": 375, "height": 740})
        page.wait_for_function("document.getElementById('compare-view').hidden")
        assert page.page_errors == []
        browser.close()
