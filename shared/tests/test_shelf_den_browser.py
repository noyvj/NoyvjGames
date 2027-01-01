"""The 3D den of the movie shelf, in a headless browser (WebGL is drawn in software there).

The flat page is served from this repository and the backend is the fake one. The one thing fetched from
outside is Three.js, from the same address the page uses; SHELF_THREE_JS may point at a local copy instead,
and without either the tests that draw the room are skipped. Set SHELF_SHOTS to a folder for screenshots.
"""
import math
import os
from pathlib import Path

import pytest

from test_shelf_browser import backend, open_shelf, overflow  # noqa: F401  (backend is a fixture)
from test_shelf_sets_browser import api, mark, shot

THREE = "https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
_engine = {}
PHONE = (375, 740)


def engine(route):
    if "body" not in _engine:
        local = os.environ.get("SHELF_THREE_JS")
        try:
            _engine["body"] = Path(local).read_bytes() if local else route.fetch(timeout=20000).body()
        except Exception:
            _engine["body"] = None
    if _engine["body"] is None:
        return route.abort()
    return route.fulfill(status=200, content_type="application/javascript", body=_engine["body"])


def stock(b):
    """Seen films from both series and the universe, some loose ones, and one hand-arranged shelf."""
    mark(b, 100, 102, 105, 110, 111, 112, 120, stars=4)
    mark(b, *range(130, 142))
    for _ in range(6):
        api(b, "POST", "/shelf/sets/refresh", {"limit": 10})
    made = api(b, "POST", "/shelf/custom", {"name": "Favourites"})
    base = f"/shelf/custom/{made['id']}"
    api(b, "POST", base + "/decorations", {"decoration": "bookend-left"})
    for number in (100, 133):
        api(b, "POST", base + "/items", {"tmdb_id": number})
    api(b, "POST", base + "/decorations", {"decoration": "plant"})


def debug(page, body="d"):
    return page.evaluate("(() => { const d = window.Shelf.den && window.Shelf.den.debug && window.Shelf.den.debug();"
                         " return d && d.ready !== undefined ? (" + body + ") : null; })()")


def wait_den(page, test="d.ready && !d.busy", timeout=30000):
    page.wait_for_function("() => { const d = window.Shelf.den && window.Shelf.den.debug && window.Shelf.den.debug();"
                           " return Boolean(d && d.ready !== undefined && (" + test + ")); }", timeout=timeout)


def enter(harness, b, *, size=(1100, 800), touch=False, init=()):
    h = open_shelf(harness, b, size=size, touch=touch, hash_="#shelf", init=init)
    h.context.route(THREE, engine)
    h.page.wait_for_selector(".den-link")
    h.page.click(".den-link")
    h.page.wait_for_selector(".den-canvas, .den-message button:has-text('Try again')", timeout=30000)
    if _engine.get("body") is None:
        pytest.skip("Three.js could not be fetched")
    wait_den(h.page)
    return h


def test_the_den_is_only_loaded_when_opened_and_holds_the_shelves_in_order(harness, backend):
    b = backend()
    stock(b)
    h = open_shelf(harness, b, hash_="#shelf")
    h.context.route(THREE, engine)
    page = h.page
    page.wait_for_selector(".den-link")
    loaded = lambda: page.evaluate("[...document.scripts].map(s => s.src).filter(s => /three|shelf-den-(?!open)|shelf-den\\.js/.test(s)).length")
    assert loaded() == 0
    page.click(".den-link")
    page.wait_for_selector(".den-canvas, .den-message button:has-text('Try again')", timeout=30000)
    if _engine.get("body") is None:
        pytest.skip("Three.js could not be fetched")
    wait_den(page)
    assert loaded() >= 6

    d = debug(page)
    assert d["sections"][:2] == ["Favourites", "Everything else"]
    assert d["sections"][2] == "Marvel Cinematic Universe" and len(d["sections"]) == 5
    assert d["decor"] == ["bookend-left", "plant"]
    mine = [f["title"] for f in d["films"] if f["section"] == "Favourites"]
    assert mine == ["The Long Night Shift", "Film 33"]
    rest = [f["title"] for f in d["films"] if f["section"] == "Everything else"]
    assert "Film 33" not in rest and "Film 30" in rest and len(rest) == 11
    pair = [(f["title"], f["seen"]) for f in d["films"] if f["section"] == "Harbour Pair"]
    assert [seen for _, seen in pair] == [True, False]       # the film not seen is a gap in its place
    assert not h.errors

    page.click(".den-back")
    page.wait_for_selector("#view-shelf:not([hidden])")
    assert page.evaluate("[document.querySelectorAll('canvas.den-canvas').length, window.Shelf.den.debug(),"
                         " document.documentElement.classList.contains('den-open')]") == [0, None, False]
    page.click(".den-link")                                   # and again, from the files already fetched
    wait_den(page)
    assert debug(page, "d.slots") == d["slots"] and not h.errors


def test_a_case_comes_out_turns_over_and_opens_the_film_card(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b, size=PHONE, touch=True)
    page = h.page
    debug(page, "d.visit('The Long Night Shift')")
    wait_den(page)
    page.wait_for_timeout(700)
    shot(page, "den-shelf-375")
    spot = debug(page, "d.screenOf('The Long Night Shift')")
    assert spot["visible"] and 0 < spot["x"] < PHONE[0] and 0 < spot["y"] < PHONE[1]
    page.touchscreen.tap(spot["x"], spot["y"])
    wait_den(page, "d.held === 'The Long Night Shift'")
    page.wait_for_timeout(900)
    shot(page, "den-held-375")
    assert page.locator(".den-held-title").inner_text() == "The Long Night Shift (1980)"
    assert page.locator(".den-stick").is_hidden()
    page.click(".den-held >> text=Turn over")
    wait_den(page, "Math.abs(d.side - Math.PI) < 0.01")
    page.wait_for_timeout(600)
    shot(page, "den-back-375")
    page.click(".den-card")
    page.wait_for_selector("#movie[open]")
    assert "The Long Night Shift" in page.locator("#movie").inner_text()
    page.keyboard.press("Escape")                              # closes the card, not the case
    page.wait_for_selector("#movie", state="hidden")
    assert debug(page, "d.held") == "The Long Night Shift"
    page.click(".den-held >> text=Put back")
    wait_den(page, "d.held === null")
    assert page.locator(".den-held").is_hidden() and page.locator(".den-stick").is_visible()
    assert not h.errors


def test_a_change_to_the_lists_rebuilds_the_room_and_keeps_your_place(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b)
    page = h.page
    debug(page, "d.visit('Film 30')")
    wait_den(page)
    page.click(".den-goto")
    page.fill("#den-find", "Film 30")
    page.click(".den-list[aria-label='Films found'] button >> nth=0")
    wait_den(page, "d.held === 'Film 30'")
    before = debug(page)
    mark(b, 150)                                               # what marking a film on its card does
    page.evaluate("window.Shelf.changed()")
    wait_den(page, "d.slots === %d && d.held === 'Film 30'" % (before["slots"] + 1))
    after = debug(page)
    assert (after["at"]["x"], after["at"]["z"]) == (before["at"]["x"], before["at"]["z"])
    assert after["memory"]["textures"] <= before["memory"]["textures"] + 8 and not h.errors


def test_walking_stops_at_the_walls_and_furniture(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b)
    page = h.page
    room = debug(page, "d.room")

    def inside():
        at = debug(page, "d.at")
        assert abs(at["x"]) < room["w"] / 2 - 0.2 and -room["d"] + 0.25 < at["z"] < room["front"] - 0.1, at
        return at

    def walk(key, ms):
        page.keyboard.down(key)
        page.wait_for_timeout(ms)
        page.keyboard.up(key)
        return inside()

    start = inside()
    ahead = walk("w", 2500)                                    # into the bookcases
    assert ahead["z"] <= start["z"] and walk("w", 500)["z"] == pytest.approx(ahead["z"], abs=0.05)
    walk("s", 3500)                                            # back into the furniture and the front wall
    walk("a", 3000)
    walk("d", 5000)
    before = inside()["yaw"]
    assert abs(walk("ArrowLeft", 400)["yaw"] - before) > 0.2
    assert not h.errors


def test_the_stick_drags_and_a_tap_on_the_floor_glides(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b, size=PHONE, touch=True)
    page = h.page
    page.wait_for_timeout(300)
    start = debug(page, "d.at")
    box = page.locator(".den-stick").bounding_box()
    middle = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.move(*middle)
    page.mouse.down()
    page.mouse.move(middle[0], middle[1] + 50, steps=3)        # pull down: step back
    page.wait_for_timeout(700)
    page.mouse.up()
    back = debug(page, "d.at")
    assert back["z"] > start["z"] + 0.15
    page.wait_for_timeout(300)
    assert debug(page, "d.at.z") == pytest.approx(back["z"], abs=0.02)

    page.mouse.move(200, 420)                                   # drag to look
    page.mouse.down()
    page.mouse.move(320, 420, steps=5)
    page.mouse.up()
    turned = debug(page, "d.at")
    assert abs(turned["yaw"] - back["yaw"]) > 0.15 and debug(page, "d.held") is None

    page.mouse.move(200, 400)                                   # look down, then tap the floor
    page.mouse.down()
    page.mouse.move(200, 160, steps=5)
    page.mouse.up()
    before = debug(page, "d.at")
    page.touchscreen.tap(190, 600)
    wait_den(page)
    page.wait_for_timeout(1500)
    after = debug(page, "d.at")
    assert math.hypot(after["x"] - before["x"], after["z"] - before["z"]) > 0.2
    assert not h.errors


def test_go_to_shelf_and_find_a_film(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b, size=PHONE, touch=True)
    page = h.page
    page.click(".den-goto")
    names = page.locator(".den-list[aria-label='Shelves'] button").all_text_contents()
    assert names[0] == "Favourites" and names[1].startswith("Everything else")
    assert "Harbour Pair · 1 of 2" in names
    shot(page, "den-goto-375")
    page.click(".den-panel button:has-text('Harbour Pair')")
    wait_den(page)
    page.wait_for_timeout(500)
    assert page.locator(".den-panel").is_hidden()
    shot(page, "den-set-375")

    page.click(".den-goto")
    page.fill("#den-find", "orchard")
    page.click(".den-list[aria-label='Films found'] button >> nth=0")
    wait_den(page, "d.held !== null")
    assert "Orchard" in debug(page, "d.held")
    page.keyboard.press("Escape")
    wait_den(page, "d.held === null")
    page.click(".den-goto")
    page.fill("#den-find", "nothing like this")
    assert "Not in the den." in page.locator(".den-panel").inner_text()
    assert not h.errors


def test_the_pictures_match_the_set_pages_runs_of_five_or_ten(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b)
    page = h.page
    page.click(".den-goto")
    page.click(".den-panel button:has-text('Marvel Cinematic Universe')")
    wait_den(page, "!d.busy && (d.art || []).includes('universe-mcu')")
    page.wait_for_timeout(800)
    shot(page, "den-mcu-desktop")

    def check():
        detail = api(b, "GET", "/shelf/sets/universe-mcu")
        size, films = detail["mural"]["block_size"], detail["shelves"][0]["films"]
        for index in (0, 4, 5, 9, 11):
            art = debug(page, "d.artOf(%s, 'Marvel Cinematic Universe')" % repr(films[index]["title"]))
            block = detail["mural"]["blocks"][index // size]
            assert (art["mural"], art["muralY"]) == (block["path"], block["y"])
            assert art["blockIndex"] == index % size
            assert art["blockSize"] == min(size, len(films) - index // size * size)
        return size

    assert check() == 5
    page.click(".den-back")
    api(b, "PUT", "/shelf/sets/universe-mcu/mural-size", {"block_size": 10})
    page.click(".den-link")
    wait_den(page, "(d.art || []).includes('universe-mcu')")
    assert check() == 10 and not h.errors


def test_effects_have_switches_and_start_off_under_reduced_motion(harness, backend):
    b = backend()
    stock(b)
    h = enter(harness, b, init=["localStorage.setItem('hub_reduced_motion', 'true')"])
    page = h.page
    page.wait_for_timeout(2500)
    first = debug(page, "d.draws")
    page.wait_for_timeout(1000)
    assert debug(page, "d.draws") == first                     # a still room is not drawn again and again
    page.click(".den-options")
    boxes = page.locator(".den-check input")
    assert boxes.count() == 4 and not any(boxes.nth(i).is_checked() for i in range(4))
    boxes.nth(3).check()
    page.wait_for_timeout(600)
    assert debug(page, "d.draws") > first + 3
    assert '"dust":true' in page.evaluate("localStorage.getItem('shelf-den-fx')")

    debug(page, "d.visit('Film 30')")                          # with gliding off, a jump
    assert debug(page, "d.busy") is False
    assert not h.errors


def test_an_empty_collection_says_so(harness, backend):
    b = backend()
    h = enter(harness, b, size=PHONE, touch=True)
    assert "Nothing on the shelves yet" in h.page.locator(".den-note").inner_text()
    assert debug(h.page, "d.slots") == 0 and not h.errors


@pytest.mark.parametrize("width", [320, 375])
def test_the_dens_controls_fit_a_phone(harness, backend, width):
    b = backend()
    stock(b)
    h = enter(harness, b, size=(width, 640), touch=True)
    page = h.page

    def check():
        assert overflow(page) <= 0
        small = page.evaluate("""[...document.querySelectorAll('#view-den button, #view-den input[type=search]')]
            .filter(b => b.offsetParent).filter(b => { const r = b.getBoundingClientRect();
              return r.height < 43.5 || r.left < 0 || r.right > innerWidth + 0.5; }).map(b => b.textContent)""")
        assert small == []

    check()
    page.click(".den-options")
    check()
    page.click(".den-goto")
    check()
    page.click(".den-panel button:has-text('Favourites')")
    wait_den(page)
    debug(page, "d.visit('Film 33')")
    wait_den(page)
    page.click(".den-goto")
    page.fill("#den-find", "Film 33")
    page.click(".den-list[aria-label='Films found'] button >> nth=0")
    wait_den(page, "d.held === 'Film 33'")
    check()


def test_two_thousand_films_keep_textures_and_draws_bounded(harness, backend):
    b = backend()
    b.send({"seed": 2000})
    b.send({"series": 300})
    for _ in range(40):
        if not api(b, "POST", "/shelf/sets/refresh", {"limit": 10}).get("pending"):
            break
    h = enter(harness, b, size=PHONE, touch=True)
    page = h.page
    d = debug(page)
    assert d["slots"] >= 2000 and d["units"] > 10 and d["room"]["islands"]
    titles = [f["title"] for f in d["films"]]
    for title in (titles[0], titles[len(titles) // 2], titles[-1], titles[700]):
        debug(page, "d.visit(%s)" % repr(title))
        wait_den(page, timeout=60000)
        page.wait_for_timeout(1200)
        now = debug(page)
        assert now["cases"]["tiles"] <= now["cases"]["capacity"] == 320
        assert now["cases"]["labels"] <= 40 and now["images"] <= 260
        assert now["calls"] < 150 and now["memory"]["textures"] <= 60 and now["memory"]["geometries"] < 400, now
    shot(page, "den-2000-375")
    assert not h.errors


def test_without_webgl_there_is_a_message_and_the_flat_shelf(harness, backend):
    b = backend()
    stock(b)
    none = ("const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext ="
            " function (kind, o) { return /webgl/.test(kind) ? null : real.call(this, kind, o); };")
    h = open_shelf(harness, b, size=PHONE, hash_="#den", init=[none], touch=True)
    page = h.page
    page.wait_for_selector(".den-message")
    assert "needs WebGL" in page.locator(".den-message").inner_text()
    shot(page, "den-no-webgl-375")
    page.click(".den-message button:has-text('Back to the shelf')")
    page.wait_for_selector("#view-shelf:not([hidden])")
    assert not h.errors


def test_an_engine_that_does_not_load_can_be_tried_again(harness, backend):
    b = backend()
    stock(b)
    h = open_shelf(harness, b, hash_="#shelf")
    page = h.page
    h.context.route(THREE, lambda route: route.abort())
    page.wait_for_selector(".den-link")
    page.click(".den-link")
    page.wait_for_selector(".den-message button:has-text('Try again')", timeout=30000)
    h.context.unroute(THREE)
    h.context.route(THREE, engine)
    page.click(".den-message button:has-text('Try again')")
    page.wait_for_selector(".den-canvas, .den-message button:has-text('Try again')", timeout=30000)
    if _engine.get("body") is None:
        pytest.skip("Three.js could not be fetched")
    wait_den(page)
    assert debug(page, "d.slots") > 0
