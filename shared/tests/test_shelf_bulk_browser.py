"""Adding a whole set or genre to a hand-arranged shelf, and the set shelf's picture to every five (or ten)
spines, in headless Chromium against the real backend with a fake TMDB (shelf_fake_backend.py)."""

import pytest

pytest.importorskip("fastapi")

from test_shelf_browser import backend, open_shelf, overflow  # noqa: E402,F401
from test_shelf_sets_browser import api, mark, shot  # noqa: E402

SEEN = (100, 102, 105, 110, 111, 112)       # three of the made-up universe's twelve films are seen
MCU = "Marvel Cinematic Universe"


def started(harness, backend, hash_, seen=SEEN, size=(375, 740), **kwargs):
    b = backend()
    mark(b, *seen)
    api(b, "POST", "/shelf/sets/refresh", {"limit": 5})
    while api(b, "POST", "/shelf/sets/refresh", {"limit": 5})["pending"]:
        pass
    h = open_shelf(harness, b, size=size, hash_=hash_, touch=True, **kwargs)
    return b, h, h.page


def shelves(b):
    return api(b, "GET", "/shelf/custom")["shelves"]


def wait_text(page, selector, part):
    page.wait_for_function("([s, t]) => (document.querySelector(s)?.textContent || '').includes(t)",
                           arg=[selector, part])


def targets_ok(page, where):
    page.wait_for_timeout(200)
    assert overflow(page) == 0, where
    small = page.eval_on_selector_all(
        "main button, main select, main input:not([type=checkbox]):not([type=radio]), main label.check,"
        " dialog[open] button, dialog[open] select, dialog[open] input[type=text], dialog[open] label.check",
        "els => els.filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height &&"
        " (r.height < 43.5 || r.width < 30); }).map(e => e.outerHTML.slice(0, 90))")
    assert small == [], where


def test_a_whole_set_goes_onto_a_new_shelf_from_its_page_and_undo_takes_it_away(harness, backend):
    b, h, page = started(harness, backend, "#set/universe-mcu")
    page.click("#set-shelf")
    wait_text(page, "#pick .bulk-line", "This adds 12 films")
    assert "9 of them you have not seen" in page.inner_text("#pick .bulk-line")
    assert page.input_value("#bulk-name") == MCU and page.input_value("#bulk-shelf") == ""
    page.click("#pick >> text=Only the ones I have seen")
    wait_text(page, "#pick .bulk-line", "This adds 3 films")
    page.click("#pick >> text=All released films")
    wait_text(page, "#pick .bulk-go", "Add 12 films")
    page.click("#pick .bulk-go")

    page.wait_for_selector("#view-custom:not([hidden]) #bulk-done:not([hidden])")
    page.wait_for_function("document.querySelectorAll('#case .spine').length === 12")
    assert page.locator("#case .spine.unseen").count() == 9 and page.inner_text("#h-custom") == MCU
    assert "Added 12 films" in page.inner_text("#bulk-done-text")
    assert [s["name"] for s in shelves(b)] == [MCU]
    page.click("#bulk-done-undo")
    page.wait_for_selector("#view-set:not([hidden]) .sp")               # the new shelf went too, back where we were
    assert shelves(b) == [] and h.errors == []


def test_the_seen_films_go_onto_a_shelf_named_after_the_set(harness, backend):
    b, h, page = started(harness, backend, "#collections")
    number = api(b, "POST", "/shelf/custom", {"name": "marvel cinematic universe"})["id"]
    api(b, "POST", "/shelf/custom", {"name": "Other"})
    api(b, "POST", f"/shelf/custom/{number}/decorations", {"decoration": "plant"})
    page.click('.set[data-set="universe-mcu"] a.set-head')
    page.click("#set-shelf")
    page.wait_for_function("n => document.getElementById('bulk-shelf').value === String(n)", arg=number)
    assert page.is_hidden("#bulk-name")
    page.click("#pick >> text=Only the ones I have seen")
    wait_text(page, "#pick .bulk-go", "Add 3 films")
    page.click("#pick .bulk-go")
    page.wait_for_function("document.querySelectorAll('#case .piece').length === 4")
    page.click("#bulk-done-undo")
    wait_text(page, "#bulk-done-text", "Undone: 3 films taken off.")
    page.wait_for_function("document.querySelectorAll('#case .piece').length === 1")
    assert len(shelves(b)) == 2 and h.errors == []


@pytest.mark.parametrize("width", [320, 375])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_a_set_and_a_genre_from_a_shelfs_own_page(harness, backend, width, theme):
    b, h, page = started(harness, backend, "#mine", size=(width, 740),
                         init=["localStorage.setItem('theme','%s')" % theme])
    api(b, "POST", "/shelf/actions", {"action": "want", "tmdb_id": 103})
    number = api(b, "POST", "/shelf/custom", {"name": "Big night"})["id"]
    api(b, "POST", f"/shelf/custom/{number}/decorations", {"decoration": "lamp"})
    page.evaluate("location.hash = '#custom/%d'" % number)
    page.wait_for_selector("#case .decor")

    page.click("#add-bulk")
    page.wait_for_selector("#bulk-set option[value='universe-mcu']", state="attached")
    page.select_option("#bulk-set", "collection-7")
    wait_text(page, "#bulk-panel .bulk-line", "This adds 4 films")
    targets_ok(page, "set panel")
    shot(page, f"bulk-set-{width}-{theme}")

    page.click('#bulk-panel [data-mode="genre"]')
    horror = page.locator("#bulk-genre option", has_text="Horror").get_attribute("value")
    page.select_option("#bulk-genre", horror)
    wait_text(page, "#bulk-panel .bulk-line", "This adds")
    before = page.inner_text("#bulk-panel .bulk-go")
    page.check("#bulk-want")
    page.wait_for_function("t => { const b = document.querySelector('#bulk-panel .bulk-go');"
                           " return !b.disabled && b.textContent !== t; }", arg=before)
    count = int(page.inner_text("#bulk-panel .bulk-go").split()[1])
    targets_ok(page, "genre panel")
    shot(page, f"bulk-genre-{width}-{theme}")
    page.click("#bulk-panel .bulk-go")

    page.wait_for_selector("#bulk-done:not([hidden])")
    page.wait_for_function("n => document.querySelectorAll('#case .piece').length === n", arg=count + 1)
    assert page.is_hidden("#bulk-panel")
    targets_ok(page, "done")
    shot(page, f"bulk-done-{width}-{theme}")
    page.click("#bulk-done-undo")
    page.wait_for_function("document.querySelectorAll('#case .piece').length === 1")
    page.click("#bulk-done-close")
    assert page.is_hidden("#bulk-done")

    page.evaluate("location.hash = '#set/universe-mcu'")
    page.click("#set-shelf")
    wait_text(page, "#pick .bulk-go", "Add 12 films")
    targets_ok(page, "dialog")
    assert page.eval_on_selector("dialog#pick", "d => d.scrollWidth - d.clientWidth") <= 0
    shot(page, f"bulk-dialog-{width}-{theme}")
    assert h.errors == [] and page.evaluate("window.pwned") is None


def pictures(page):
    """The background of each spine, as the picture's file name."""
    return page.eval_on_selector_all(
        ".set-row .sp-mural", "els => els.map(e => e.style.backgroundImage.split('/').pop().replace('\")', ''))")


def wait_pictures(page, expected):
    page.wait_for_function(
        "x => JSON.stringify([...document.querySelectorAll('.set-row .sp-mural')]"
        ".map(e => e.style.backgroundImage.split('/').pop().replace('\")', ''))) === JSON.stringify(x)", arg=expected)


@pytest.mark.parametrize("width", [320, 375])
def test_a_long_set_has_a_picture_to_every_five_or_ten_spines(harness, backend, width):
    b, h, page = started(harness, backend, "#set/universe-mcu", size=(width, 740))
    first = ["back10.png"] * 5 + ["back15.png"] * 5 + ["back20.png"] * 2      # a seen film's, then each block's own
    wait_pictures(page, first)
    assert page.eval_on_selector_all(".sp.block-start", "els => els.map(e => e.dataset.block)") == ["1", "2"]
    xs = page.eval_on_selector_all(".set-row .sp-mural", "els => els.map(e => parseFloat(e.style.backgroundPositionX))")
    assert [round(xs[i] - xs[i + 1]) for i in (0, 1, 2, 3, 5, 6, 7, 8, 10)] == [58] * 9     # slices within a block
    assert xs[0] == xs[5]                                                                   # each starts again
    gap = page.eval_on_selector_all(".sp", "els => els.slice(3, 7).map(e => e.offsetLeft)")
    assert [gap[i + 1] - gap[i] for i in range(3)] == [58, 66, 58]
    page.wait_for_selector(".sp .sp-logo")
    shot(page, f"blocks-{width}")

    page.click("#set-edit")
    assert page.eval_on_selector_all("#mural-blocks button", "els => els.map(e => e.textContent)") == ["1–5", "6–10", "11–12"]
    assert page.get_attribute('#mural-size [data-size="5"]', "aria-pressed") == "true"
    page.click('#mural-blocks [data-block="1"]')
    assert page.eval_on_selector_all(".sp.in-block", "els => els.map(e => e.dataset.block)") == ["1"] * 5
    assert page.eval_on_selector(".set-row", "r => r.scrollLeft > 200")
    targets_ok(page, "editing")
    shot(page, f"blocks-editing-{width}")
    page.click('#mural-choices [data-path="/back17.png"]')
    changed = first[:5] + ["back17.png"] * 5 + first[10:]
    wait_pictures(page, changed)
    page.locator("#mural-y").fill("5")
    for _ in range(100):
        mural = api(b, "GET", "/shelf/sets/universe-mcu")["mural"]
        if mural["blocks"][1]["y"] == 5:
            break
        page.wait_for_timeout(50)
    assert [(x["chosen"], x["y"]) for x in mural["blocks"]] == [(None, 50), ("/back17.png", 5), (None, 50)]
    page.reload()
    wait_pictures(page, changed)

    page.click("#set-edit")
    page.click('#mural-size [data-size="10"]')
    wait_pictures(page, ["back10.png"] * 10 + ["back20.png"] * 2)
    assert page.eval_on_selector_all("#mural-blocks button", "els => els.map(e => e.textContent)") == ["1–10", "11–12"]
    page.click('#mural-size [data-size="5"]')
    wait_pictures(page, changed)                                        # the choices made at five are kept
    page.click('#mural-blocks [data-block="1"]')
    page.click("#mural-reset")
    wait_pictures(page, first)
    assert overflow(page) == 0 and h.errors == [] and page.evaluate("window.pwned") is None
