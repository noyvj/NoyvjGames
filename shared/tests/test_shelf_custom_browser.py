"""The movie shelf's hand-arranged shelves and decorations in headless Chromium, against the real backend
with a fake TMDB (shelf_fake_backend.py). Finger dragging is driven with real touch events."""

import base64
import json

import pytest

pytest.importorskip("fastapi")

from conftest import API  # noqa: E402
from test_shelf_browser import backend, open_shelf, overflow  # noqa: E402,F401


def call(b, method, path, body=None):
    headers = {"authorization": "Bearer " + b.tokens["noyvj"]}
    if body is not None:
        headers["content-type"] = "application/json"
        body = base64.b64encode(json.dumps(body).encode()).decode()
    out = b.send({"method": method, "path": path, "headers": headers, "body": body})
    assert out["status"] == 200, (path, out["status"], base64.b64decode(out["body"]))
    return json.loads(base64.b64decode(out["body"]))


def shelf_of(b, name="Night shelf", films=0, decorations=()):
    """A shelf made straight through the API, with the first `films` seeded films on it."""
    number = call(b, "POST", "/shelf/custom", {"name": name})["id"]
    ids = [i["id"] for i in call(b, "GET", "/shelf/items?list=seen")["items"]]
    for item_id in ids[:films]:
        call(b, "POST", f"/shelf/custom/{number}/items", {"item_id": item_id})
    for key in decorations:
        call(b, "POST", f"/shelf/custom/{number}/decorations", {"decoration": key})
    return number


def standing(b, number):
    shelf = next(s for s in call(b, "GET", "/shelf/custom")["shelves"] if s["id"] == number)
    return [e.get("decoration") or e["item"]["title"][-4:] for e in shelf["entries"]]


def wait_standing(page, b, number, expected):
    for _ in range(100):
        if standing(b, number) == expected:
            return
        page.wait_for_timeout(50)
    raise AssertionError(f"expected {expected}, got {standing(b, number)}")


def on_screen(page):
    return page.eval_on_selector_all("#case .piece", "els => els.map(e => e.querySelector('.decor-art') ? "
                                     "e.getAttribute('aria-label') : e.title.slice(-4))")


def middle(page, index, selector="#case .piece"):
    box = page.locator(selector).nth(index).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_make_fill_rename_reorder_and_delete_shelves(harness, backend):
    b = backend()
    b.send({"seed": 4})
    h = open_shelf(harness, b, size=(390, 780), hash_="#mine")
    page = h.page
    page.wait_for_selector("#mine-note >> text=No shelves of your own yet")
    page.fill("#new-shelf-name", "The Hunger Games")
    page.click("#new-shelf >> text=Make shelf")
    page.wait_for_selector("#view-custom:not([hidden]) >> text=Nothing on this shelf yet")

    page.click("#add-films")
    page.wait_for_selector("#add-list li")
    page.click('[aria-label="Add Shelf film 0001"]')
    page.wait_for_selector("#case .spine")
    page.fill("#add-find", "0002")
    page.click('[aria-label="Add Shelf film 0002"]')
    page.wait_for_function("document.querySelectorAll('#case .spine').length === 2")
    page.click('[aria-label="Take off Shelf film 0002"]')
    page.wait_for_function("document.querySelectorAll('#case .spine').length === 1")

    page.click("#add-decor")
    assert page.is_hidden("#add-panel")
    page.click('[data-decor="plant"]')
    page.click('[data-decor="bookend-right"]')
    page.wait_for_function("document.querySelectorAll('#case .piece').length === 3")
    assert page.is_disabled('[data-decor="clapperboard"]')
    assert "See 10 films (4 of 10)" in page.inner_text("#decor-list")
    number = call(b, "GET", "/shelf/custom")["shelves"][0]["id"]
    wait_standing(page, b, number, ["0001", "plant", "bookend-right"])

    page.click("#rename-toggle")
    page.fill("#rename-name", '<img src=x onerror="window.pwned=1">')
    page.click("#rename-form >> text=Save name")
    page.wait_for_function("document.getElementById('h-custom').textContent.startsWith('<img')")

    page.click(".back-link[href='#mine']")
    page.wait_for_selector("#mine-list .set")
    assert page.locator("#mine-list .lane .slot").count() == 3
    page.fill("#new-shelf-name", "Second")
    page.press("#new-shelf-name", "Enter")
    page.wait_for_selector("#h-custom >> text=Second")
    page.click(".back-link[href='#mine']")
    page.wait_for_function("document.querySelectorAll('#mine-list .set').length === 2")
    page.click('[aria-label="Move Second up"]')
    page.wait_for_function("document.querySelector('#mine-list h3').textContent === 'Second'")
    for _ in range(100):
        if [s["name"] for s in call(b, "GET", "/shelf/custom")["shelves"]][0] == "Second":
            break
        page.wait_for_timeout(50)
    page.reload()
    page.wait_for_function("document.querySelector('#mine-list h3')?.textContent === 'Second'")

    page.click('[aria-label="Open the shelf Second"]')
    page.wait_for_selector("#delete-shelf:visible")
    page.click("#delete-shelf")
    assert len(call(b, "GET", "/shelf/custom")["shelves"]) == 2           # one tap only asks
    page.click("#delete-shelf >> text=Tap again to delete")
    page.wait_for_selector("#view-mine:not([hidden])")
    page.wait_for_function("document.querySelectorAll('#mine-list .set').length === 1")
    assert page.evaluate("window.pwned") is None and h.errors == []


def test_a_film_goes_on_a_shelf_from_search_and_from_its_card(harness, backend):
    b = backend()
    number = shelf_of(b, "Favourites")
    h = open_shelf(harness, b, size=(375, 740))
    page = h.page
    page.wait_for_selector("#deck .card[data-id]")
    first = page.inner_text("#deck .card h3")
    page.click("#deck .card-details")                       # from the feed's card: not a swipe
    page.click("dialog#movie .back >> text=Put on a shelf")
    page.click("#pick >> text=Favourites")
    page.wait_for_selector('#pick .pick[aria-pressed="true"]')
    page.keyboard.press("ArrowRight")                       # keys do not swipe behind a dialog
    page.click("#pick >> text=Done")
    page.click("dialog#movie .back >> text=Close")
    assert page.inner_text("#deck .card h3") == first
    assert call(b, "GET", "/shelf/items?list=seen")["items"] == []

    page.click('#tabs [data-view="search"]')
    page.fill("#q", "lanterns")
    page.press("#q", "Enter")
    page.click('[aria-label="Put Paper Lanterns on a shelf"]')
    page.fill("#pick-name", "Lit ones")
    page.click("#pick >> text=Make and add")
    page.wait_for_selector('#pick .pick[aria-pressed="true"] >> text=Lit ones')
    page.click("#pick >> text=Favourites")
    page.wait_for_function("document.querySelectorAll('#pick .pick[aria-pressed=\"true\"]').length === 2")
    page.click("#pick >> text=Done")

    page.click('#tabs [data-view="shelf"]')
    page.click('#view-shelf .segments >> text=My shelves')
    page.click('[aria-label="Open the shelf Favourites"]')
    page.wait_for_function("document.querySelectorAll('#case .spine.unseen').length === 2")
    page.click("#case .spine >> nth=1")                    # the card, then "Seen it" and "Remove"
    page.click("dialog#movie .poster-turn")
    page.wait_for_timeout(700)
    page.click("dialog#movie .back >> text=Seen it")
    page.wait_for_function("document.querySelectorAll('#case .spine.unseen').length === 1")
    page.click("dialog#movie .back >> text=Remove")
    page.wait_for_function("document.querySelectorAll('#case .spine').length === 1")
    assert len(standing(b, number)) == 1 and h.errors == []


def arrange(harness, b, size=(1100, 800), touch=False, films=5, decorations=("plant",)):
    number = shelf_of(b, films=films, decorations=decorations)
    h = open_shelf(harness, b, size=size, touch=touch, hash_=f"#custom/{number}")
    page = h.page
    page.wait_for_function("n => document.querySelectorAll('#case .piece').length === n",
                           arg=films + len(decorations))
    return number, h, page


def test_dragging_with_a_mouse_keys_and_buttons(harness, backend):
    b = backend()
    b.send({"seed": 5})
    number, h, page = arrange(harness, b)
    start = ["0000", "0001", "0002", "0003", "0004", "plant"]
    assert standing(b, number) == start

    page.mouse.move(*middle(page, 0))                      # not arranging: a drag changes nothing
    page.mouse.down()
    page.mouse.move(*middle(page, 3), steps=5)
    page.mouse.up()
    page.wait_for_timeout(200)
    assert standing(b, number) == start
    if page.locator("dialog#movie[open]").count():
        page.keyboard.press("Escape")

    page.click("#arrange-toggle")
    page.wait_for_timeout(400)
    x, y = middle(page, 2)
    page.mouse.move(*middle(page, 0))
    page.mouse.down()
    page.mouse.move(x + 8, y, steps=8)
    assert page.locator(".drag-ghost").count() == 1
    page.mouse.up()
    wait_standing(page, b, number, ["0001", "0002", "0000", "0003", "0004", "plant"])
    assert page.locator(".drag-ghost").count() == 0 and page.locator("dialog#movie[open]").count() == 0

    x, y = middle(page, 0)                                 # a decoration moves the same way
    page.mouse.move(*middle(page, 5))
    page.mouse.down()
    page.mouse.move(x - 8, y, steps=8)
    page.mouse.up()
    wait_standing(page, b, number, ["plant", "0001", "0002", "0000", "0003", "0004"])

    page.wait_for_timeout(400)
    page.click("#case .piece >> nth=1")                    # pick one out, then the buttons
    assert page.inner_text("#arrange-text") == "Shelf film 0001"
    assert page.locator("dialog#movie[open]").count() == 0
    page.click('#arrange-bar [data-move="right"]')
    page.click('#arrange-bar [data-move="end"]')
    wait_standing(page, b, number, ["plant", "0002", "0000", "0003", "0004", "0001"])
    assert page.is_disabled('#arrange-bar [data-move="right"]')
    page.click('#arrange-bar [data-move="left"]')
    wait_standing(page, b, number, ["plant", "0002", "0000", "0003", "0001", "0004"])

    page.focus("#case .piece >> nth=4")                    # and the keyboard
    page.keyboard.press("Home")
    page.keyboard.press("ArrowRight")
    wait_standing(page, b, number, ["plant", "0001", "0002", "0000", "0003", "0004"])
    assert page.evaluate("document.activeElement.title") == "Shelf film 0001"
    page.keyboard.press("Delete")
    wait_standing(page, b, number, ["plant", "0002", "0000", "0003", "0004"])
    page.click("#arrange-remove")
    page.wait_for_function("document.querySelectorAll('#case .piece').length === 4")
    page.click("#arrange-done")
    assert page.is_hidden("#arrange-bar")
    page.click("#case .spine >> nth=0")
    page.wait_for_selector("dialog#movie[open]")
    assert h.errors == []


class Finger:
    def __init__(self, h):
        self.page = h.page
        self.cdp = h.context.new_cdp_session(h.page)

    def send(self, kind, x=None, y=None):
        points = [] if x is None else [{"x": x, "y": y}]
        self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

    def drag(self, start, end, hold):
        self.send("touchStart", *start)
        self.page.wait_for_timeout(hold)
        for step in range(1, 13):
            self.send("touchMove", start[0] + (end[0] - start[0]) * step / 12, start[1] + (end[1] - start[1]) * step / 12)
            self.page.wait_for_timeout(16)
        self.send("touchEnd")


def test_a_finger_holds_to_drag_and_a_swipe_still_scrolls(harness, backend):
    b = backend()
    b.send({"seed": 40})
    number, h, page = arrange(harness, b, size=(375, 640), touch=True, films=40, decorations=())
    finger = Finger(h)
    page.click("#arrange-toggle")
    page.wait_for_timeout(200)
    before = standing(b, number)

    page.evaluate("window.scrollTo(0, 0)")
    x, y = middle(page, 1)
    finger.drag((x, y), (x, y - 220), hold=0)               # a swipe that starts on a spine
    page.wait_for_function("window.scrollY > 80")
    page.wait_for_timeout(600)
    assert standing(b, number) == before and on_screen(page) == before

    page.evaluate("window.scrollTo(0, document.getElementById('case').offsetTop - 150)")
    page.wait_for_timeout(300)
    held_at = page.evaluate("window.scrollY")
    start, target = middle(page, 0), middle(page, 3)
    finger.drag(start, (target[0] + 8, target[1]), hold=450)  # held first: it moves, the page does not
    wait_standing(page, b, number, before[1:4] + before[:1] + before[4:])
    assert page.evaluate("window.scrollY") == held_at
    assert page.locator(".drag-ghost").count() == 0 and page.locator("dialog#movie[open]").count() == 0

    page.wait_for_timeout(400)
    finger.send("touchStart", *middle(page, 0))              # held near the foot of the screen: it scrolls along
    page.wait_for_timeout(450)
    finger.send("touchMove", 180, 600)
    page.wait_for_function("y => window.scrollY > y + 100", arg=held_at)
    finger.send("touchCancel")
    page.wait_for_timeout(300)
    assert page.locator(".drag-ghost").count() == 0
    assert standing(b, number) == before[1:4] + before[:1] + before[4:]
    assert h.errors == []


def test_milestones_unlock_on_the_page(harness, backend):
    b = backend()
    b.send({"seed": 12})
    number = shelf_of(b, films=1)
    h = open_shelf(harness, b, hash_=f"#custom/{number}")
    page = h.page
    page.wait_for_function("document.getElementById('toast').textContent.includes('Clapperboard')")
    page.click("#add-decor")
    page.click('[data-decor="clapperboard"]')
    page.wait_for_selector("#case .decor[aria-label=Clapperboard]")
    assert "See 50 films (12 of 50)" in page.inner_text("#decor-list")
    keys = page.eval_on_selector_all("#decor-list [data-decor]", "els => els.map(e => e.dataset.decor)")
    assert len(keys) == 17
    for key in keys:                                        # every one has a drawing
        assert page.locator(f'#decor-list [data-decor="{key}"] .decor-art > *').count() >= 3, key
    assert h.errors == []


def test_more_filters_hold_the_extra_presets(harness, backend):
    b = backend()
    h = open_shelf(harness, b, size=(320, 640))
    page = h.page
    page.wait_for_selector("#deck .card[data-id]")
    chips = page.eval_on_selector_all("#chips button", "els => els.map(e => e.textContent)")
    assert chips[:3] == ["For you", "More filters ▾", "Popular"] and "1950s" not in chips
    page.click("#more-toggle")
    assert overflow(page) == 0
    page.click('#more-presets [data-preset="genre-28"]')
    assert page.is_hidden("#more-presets")
    page.wait_for_selector('#chips [data-current="genre-28"][aria-pressed="true"]')
    assert page.eval_on_selector_all("#chips button", "els => els[1].textContent") == "Action"
    for _ in range(50):
        if any("genres=28" in path for _, path in b.calls):
            break
        page.wait_for_timeout(50)
    assert any("genres=28" in path for _, path in b.calls)
    page.click('[data-preset="popular"]')
    page.wait_for_selector("#chips [data-current]", state="detached")
    assert h.errors == []


def test_two_thousand_films_and_a_long_shelf_stay_quick(harness, backend):
    b = backend()
    b.send({"seed": 2000})
    number, h, page = arrange(harness, b, size=(375, 740), touch=True, films=150, decorations=("lamp",))
    page.click("#add-films")
    page.wait_for_selector("#add-list li")
    assert page.locator("#add-list li").count() == 40
    page.fill("#add-find", "film 1999")
    page.wait_for_function("document.querySelectorAll('#add-list li').length === 1")
    page.click("#arrange-toggle")
    page.click("#case .piece >> nth=0")
    page.click('#arrange-bar [data-move="end"]')
    wait_standing(page, b, number, standing(b, number))
    for _ in range(60):
        if standing(b, number)[-1] == "0000":
            break
        page.wait_for_timeout(50)
    assert standing(b, number)[-1] == "0000" and overflow(page) == 0 and h.errors == []


@pytest.mark.parametrize("width", [320, 375, 1280])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_custom_shelves_fit_every_width(harness, backend, width, theme):
    b = backend()
    b.send({"seed": 12})
    call(b, "GET", "/shelf/custom")
    number = shelf_of(b, "A shelf with a really very long name that goes on and on", films=6,
                      decorations=("bookend-left", "popcorn", "bookend-right"))
    h = open_shelf(harness, b, size=(width, 740), init=["localStorage.setItem('theme','%s')" % theme], hash_="#mine")
    page = h.page

    def check(view):
        page.wait_for_timeout(150)
        assert overflow(page) == 0, view
        small = page.eval_on_selector_all(
            "main button, #arrange-bar button, #tabs button, main select, main input:not([type=checkbox])",
            "els => els.filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height &&"
            " (r.height < 43.5 || r.width < 30); }).map(e => e.outerHTML.slice(0, 90))")
        assert small == [], view

    page.wait_for_selector("#mine-list .set")
    check("mine")
    page.click(".set-head")
    page.wait_for_selector("#case .piece")
    for button in ("#add-films", "#add-decor", "#rename-toggle"):
        page.click(button)
        check(button)
    page.click("#arrange-toggle")
    page.click("#case .piece >> nth=0")
    check("arranging")
    bar = page.locator("#arrange-bar").bounding_box()
    assert bar["x"] >= 0 and bar["x"] + bar["width"] <= width
    assert h.errors == []
