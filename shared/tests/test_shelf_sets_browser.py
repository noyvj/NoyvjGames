"""The movie shelf's collections, set shelves with connected spine art and "For you", in headless Chromium
against the real backend with a fake TMDB (shelf_fake_backend.py). Nothing reaches the network."""

import base64
import json
import os
import time

import pytest

pytest.importorskip("fastapi")

from test_shelf_browser import backend, open_shelf, overflow, saved, wait_saved  # noqa: E402,F401

SHOTS = os.environ.get("SHELF_SHOTS")     # a folder to keep screenshots in, for looking at by hand


def api(b, method, path, body=None):
    raw = json.dumps(body).encode() if body is not None else None
    out = b.send({"method": method, "path": path, "body": base64.b64encode(raw).decode() if raw else None,
                  "headers": {"authorization": "Bearer " + b.tokens["noyvj"], "content-type": "application/json"}})
    assert out["status"] == 200, (path, out)
    return json.loads(base64.b64decode(out["body"]))


def mark(b, *ids, action="seen", stars=None):
    for tmdb_id in ids:
        api(b, "POST", "/shelf/actions", dict({"action": action, "tmdb_id": tmdb_id}, **({"stars": stars} if stars else {})))


def shot(page, name):
    if SHOTS:
        page.wait_for_timeout(600)          # lazy pictures
        page.screenshot(path=os.path.join(SHOTS, name + ".png"))


def started(harness, backend, hash_="#collections", seen=(100, 102, 105, 110, 111, 112), **kwargs):
    b = backend()
    mark(b, *seen)
    h = open_shelf(harness, b, hash_=hash_, **kwargs)
    return b, h, h.page


def names(page):
    return page.locator("#sets-list .set h3").all_text_contents()


def test_finish_this_collection_lists_closest_first_and_adds_the_missing(harness, backend):
    b, h, page = started(harness, backend)
    page.wait_for_function("document.querySelectorAll('#sets-list .set').length === 3")
    assert names(page) == ["Harbour Pair", "The Night Shift Collection", "Marvel Cinematic Universe"]
    saga = page.locator('.set[data-set="collection-7"]')
    assert "2 of 4 seen" in saga.text_content()
    saga.locator("summary").click()
    missing = saga.locator(".missing li")
    missing.first.wait_for()
    assert missing.count() == 2 and "Paper Lanterns" in missing.first.text_content()
    missing.first.locator("button", has_text="Want").click()
    wait_saved(page, b, "want", 1)
    page.wait_for_selector('.set[data-set="collection-7"] .badge')       # redrawn, still open
    assert saga.locator(".missing li").count() == 2

    saga.locator("text=Want all 1 missing").click()
    wait_saved(page, b, "want", 2)
    page.wait_for_selector("#bulk-bar:not([hidden])")
    saga.locator("text=Mark all 2 seen").click()
    wait_saved(page, b, "seen", 8)
    page.wait_for_selector("#sets-done:not([hidden])")
    assert "The Night Shift Collection" not in names(page)
    page.click("#bulk-undo")
    wait_saved(page, b, "seen", 6)
    wait_saved(page, b, "want", 2)
    page.wait_for_function("document.querySelector('.set[data-set=\"collection-7\"]') !== null")
    page.click('#tabs [data-view="discover"]')
    assert page.is_hidden("#bulk-bar")                                  # it never covers the swipe buttons
    assert h.errors == [] and page.evaluate("window.pwned") is None


def open_set(page, key):
    page.click(f'.set[data-set="{key}"] a.button')
    page.wait_for_selector("#view-set:not([hidden]) .sp")


def test_a_set_shelf_is_one_picture_across_the_spines(harness, backend):
    b, h, page = started(harness, backend)
    page.wait_for_selector('.set[data-set="collection-7"]')
    open_set(page, "collection-7")
    assert page.evaluate("location.hash") == "#set/collection-7"
    spines = page.locator(".set-row .sp")
    assert spines.count() == 4
    assert [("unseen" in (spines.nth(i).get_attribute("class") or "")) for i in range(4)] == [False, True, False, True]
    assert "1. The Long Night Shift" in spines.first.get_attribute("aria-label")
    page.wait_for_selector(".sp .sp-logo")                              # fetched, seen films only
    assert spines.nth(0).locator(".sp-logo").count() == 1 and spines.nth(1).locator(".sp-logo").count() == 0
    assert spines.nth(1).locator(".sp-top img").count() == 0            # an unseen film is a gap
    xs = page.eval_on_selector_all(".set-row .sp-mural", "els => els.map(e => parseFloat(e.style.backgroundPositionX))")
    assert [round(xs[i] - xs[i + 1]) for i in range(3)] == [58, 58, 58]     # each spine shows the next slice
    images = page.eval_on_selector_all(".set-row .sp-mural", "els => [...new Set(els.map(e => e.style.backgroundImage))]")
    assert images == ['url("https://image.tmdb.org/t/p/w780/coll7.png")']
    assert spines.nth(2).get_attribute("title").startswith("<img src=x") and page.evaluate("window.pwned") is None
    shot(page, "set-shelf-phone" if page.viewport_size["width"] < 500 else "set-shelf")

    spines.nth(1).click()                                               # a gap opens the film's card
    page.wait_for_selector("dialog#movie[open]")
    page.click("dialog#movie .front >> text=Close")
    page.go_back()
    page.wait_for_selector("#view-collections:not([hidden])")
    assert h.errors == []


def test_the_owner_swaps_and_moves_spine_pictures_and_it_is_kept(harness, backend):
    b, h, page = started(harness, backend, hash_="#set/collection-7", size=(375, 740))
    page.wait_for_selector(".sp .sp-logo")
    page.click("#set-edit")
    assert page.get_attribute("#set-edit", "aria-pressed") == "true"
    page.locator(".sp").nth(1).click()                                  # no art for an unseen film
    page.wait_for_function("document.getElementById('toast').textContent.includes('films you have seen')")
    page.locator(".sp").first.click()
    page.wait_for_selector("dialog#art[open] .art-top img")
    assert page.locator('dialog#art [data-path="/poster0.png"]').get_attribute("aria-pressed") == "true"
    page.click('dialog#art [data-path="/still100.png"]')
    page.locator('dialog#art input[data-crop="zoom"]').fill("2.5")
    page.locator('dialog#art input[data-crop="x"]').fill("20")
    box = page.locator("dialog#art .art-top").bounding_box()
    page.mouse.move(box["x"] + 50, box["y"] + 60)
    page.mouse.down()
    page.mouse.move(box["x"] + 50, box["y"] + 20, steps=4)              # drag up: show lower
    page.mouse.up()
    assert int(page.locator('dialog#art input[data-crop="y"]').input_value()) > 25
    page.click("dialog#art >> text=Plain letters")
    shot(page, "art-editor")
    page.click("dialog#art >> text=Save")
    page.wait_for_selector("dialog#art", state="hidden")
    page.wait_for_selector(".sp >> nth=0 >> .sp-text")
    art = api(b, "GET", "/shelf/art/100")["art"]
    assert art["top_path"] == "/still100.png" and art["top_zoom"] == 2.5 and art["top_x"] == 20 and art["logo_path"] is None

    page.click('#mural-choices [aria-label="Picture 2"]')
    page.wait_for_function("document.querySelector('.sp-mural').style.backgroundImage.includes('back0')")
    page.locator("#mural-y").fill("10")
    page.wait_for_timeout(300)
    page.reload()
    page.wait_for_function("document.querySelector('.sp-mural')?.style.backgroundImage.includes('back0')")
    assert page.eval_on_selector(".sp .sp-top img", "i => i.style.transform") == "scale(2.5)"
    assert api(b, "GET", "/shelf/sets/collection-7")["mural"]["y"] == 10

    page.click("#set-edit")
    page.click("#mural-reset")
    page.wait_for_function("document.querySelector('.sp-mural').style.backgroundImage.includes('coll7')")
    assert h.errors == []


def test_a_universe_shelf_scrolls_in_itself_and_marks_all_seen(harness, backend):
    b, h, page = started(harness, backend, hash_="#set/universe-mcu", size=(375, 740), touch=True)
    page.wait_for_function("document.querySelectorAll('.set-row .sp').length === 12")
    assert "Shows will get their own shelf" in page.inner_text("#set-shelves")
    assert overflow(page) == 0
    assert page.eval_on_selector(".set-row", "r => r.scrollWidth > r.clientWidth && r.scrollLeft === 0")
    first = page.locator(".sp").first.bounding_box()
    assert first["x"] >= 0 and first["width"] >= 44
    page.wait_for_selector(".sp .sp-logo")
    shot(page, "universe-phone")
    page.click("#set-seen")
    wait_saved(page, b, "seen", 15)
    page.wait_for_function("document.getElementById('set-count').textContent.startsWith('12 of 12')")
    assert page.locator(".sp.unseen").count() == 0 and page.is_hidden("#set-seen")
    page.click("#bulk-undo")
    wait_saved(page, b, "seen", 6)
    assert h.errors == []


def test_for_you_says_why_and_a_button_takes_the_film_off_at_once(harness, backend):
    b = backend()
    mark(b, 100, stars=5)
    mark(b, 102, 105, stars=4)
    h = open_shelf(harness, b, hash_="#foryou", size=(375, 740))
    page = h.page
    # the series picks arrive once the series lists have been fetched
    page.wait_for_selector("#fy-list .why li >> text=in The Night Shift Collection")
    text = page.text_content("#fy-list")
    assert "Because you gave The Long Night Shift 5 stars" in text
    assert page.inner_text("#fy-note").startswith("Only 3 seen so far")
    ids = page.eval_on_selector_all("#fy-list .tile", "els => els.map(e => e.dataset.tmdb)")
    assert len(ids) == len(set(ids)) and not {"100", "102", "105"} & set(ids)
    shot(page, "for-you-phone")

    first = page.locator("#fy-list .tile").first
    gone = first.get_attribute("data-tmdb")
    first.locator("button", has_text="Want").click()
    assert page.locator(f'#fy-list .tile[data-tmdb="{gone}"]').count() == 0       # at once, not after the save
    wait_saved(page, b, "want", 1)

    page.select_option("#fy-provider", "Netflix")
    page.wait_for_function("document.getElementById('fy-note').textContent.startsWith('Only 3 seen')")
    assert any("provider=Netflix" in path for _, path in b.calls)
    page.wait_for_function("document.querySelectorAll('#fy-list .tile').length > 0")
    page.select_option("#fy-region", "AU")
    assert page.input_value("#fy-region") == "AU"
    page.click('#tabs [data-view="discover"]')
    assert page.input_value("#region") == "AU"                           # one country for the whole page
    assert overflow(page) == 0 and h.errors == []


def test_nothing_seen_and_no_key_still_make_sense(harness, backend):
    b = backend()
    h = open_shelf(harness, b, hash_="#foryou")
    h.page.wait_for_selector("#fy-list .tile")
    assert "Nothing is marked seen" in h.page.inner_text("#fy-note")
    h.page.click('#tabs [data-view="shelf"]')
    h.page.click('#view-shelf .segments >> text=Collections')
    h.page.wait_for_function("document.getElementById('sets-note').textContent.startsWith('Nothing yet')")
    assert h.page.get_attribute('#tabs [data-view="shelf"]', "aria-current") == "page"

    b = backend("--no-key")
    b.send({"series": 2})
    h = open_shelf(harness, b, hash_="#collections")
    h.page.wait_for_function("document.querySelectorAll('#sets-list .set').length === 2")
    h.page.click('#tabs [data-view="foryou"]')
    h.page.wait_for_function("document.getElementById('fy-note').textContent.includes('TMDB key')")
    assert h.errors == []


def test_hundreds_of_series_stay_quick(harness, backend):
    b = backend()
    b.send({"series": 400})
    start = time.time()
    h = open_shelf(harness, b, hash_="#collections", size=(375, 740), touch=True)
    h.page.wait_for_function("document.querySelectorAll('#sets-list .set').length === 400", timeout=15000)
    assert time.time() - start < 10 and overflow(h.page) == 0
    assert h.page.locator("#sets-list .missing li").count() == 0            # rows are made when opened
    assert h.errors == []


@pytest.mark.parametrize("width", [320, 375, 1280])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_new_views_do_not_scroll_sideways_and_targets_are_big_enough(harness, backend, width, theme):
    b, h, page = started(harness, backend, size=(width, 740), init=["localStorage.setItem('theme','%s')" % theme])
    page.wait_for_function("document.querySelectorAll('#sets-list .set').length === 3")
    page.locator('.set[data-set="collection-7"] summary').click()

    def check(view):
        page.wait_for_timeout(200)
        assert overflow(page) == 0, view
        small = page.eval_on_selector_all(
            "main button, main a.button, main .segments a, main summary, .back-link, #tabs button, main select,"
            " main input:not([type=checkbox])",
            "els => els.filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height &&"
            " !e.classList.contains('link') && (r.height < 43.5 || r.width < 30); }).map(e => e.outerHTML.slice(0, 90))")
        assert small == [], view
        shot(page, f"{view}-{width}-{theme}")

    check("collections")
    open_set(page, "collection-7")
    page.wait_for_selector(".sp .sp-logo")
    check("set")
    page.click("#set-edit")
    check("set-editing")
    page.locator(".sp").first.click()
    page.wait_for_selector("dialog#art[open] .art-top img")
    assert page.eval_on_selector("dialog#art", "d => d.scrollWidth - d.clientWidth") <= 0
    shot(page, f"art-{width}-{theme}")
    page.click("dialog#art >> text=Cancel")
    page.click('#tabs [data-view="foryou"]')
    page.wait_for_selector("#fy-list .tile")
    check("foryou")
    assert h.errors == []
