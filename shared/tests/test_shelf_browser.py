"""The owner-only movie shelf page (shelf/index.html) in headless Chromium, talking to the real backend
with a fake TMDB (shelf_fake_backend.py). Posters are small generated images; nothing reaches the network."""

import base64
import io
import json
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

import pytest

pytest.importorskip("fastapi")

from conftest import API, ROOT  # noqa: E402

BACKEND = Path(__file__).with_name("shelf_fake_backend.py")
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}


def png(seed, width=20, height=30):
    """A two-tone PNG, its colour picked from the name."""
    value = sum(seed.encode()) * 2654435761 % (1 << 24)
    top = bytes(((value >> 16) & 255, (value >> 8) & 255, value & 255))
    low = bytes(255 - c for c in top)
    raw = b"".join(b"\x00" + (top if y < height * 3 // 4 else low) * width for y in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def chunked(width, height, kind, rows):
    chunk = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, kind, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(b"\x00" + row for row in rows))) + chunk(b"IEND", b""))


def picture(name):
    """A stand-in for a TMDB image: stills are wide and banded (so slicing shows), logos are white blocks on
    nothing, everything else is a two-tone poster."""
    if name.startswith(("back", "coll", "still")):
        def pixel(x, y):
            band = ((x + y) // 14) % 3
            return bytes((40 + x * 200 // 160, 60 + band * 60, 220 - y * 160 // 90))
        return chunked(160, 90, 2, [b"".join(pixel(x, y) for x in range(160)) for y in range(90)])
    if name.startswith("logo"):
        on, off = b"\xff\xff\xff\xff", b"\x00\x00\x00\x00"
        return chunked(120, 40, 6, [b"".join(on if 8 < y < 32 and (x // 14) % 2 == 0 else off for x in range(120))
                                    for y in range(40)])
    return png(name)


class Backend:
    def __init__(self, *flags):
        self.process = subprocess.Popen([sys.executable, str(BACKEND), *flags], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True)
        self.tokens = json.loads(self.process.stdout.readline())["tokens"]
        self.calls = []

    def send(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def handle(self, route, request):
        if request.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        path = request.url[len(API):]
        self.calls.append((request.method, path))
        headers = {k: v for k, v in request.headers.items() if k in ("authorization", "content-type")}
        body = request.post_data_buffer
        out = self.send({"method": request.method, "path": path, "headers": headers,
                         "body": base64.b64encode(body).decode() if body else None})
        return route.fulfill(status=out["status"], content_type=out["type"], body=base64.b64decode(out["body"]),
                             headers=CORS)

    def stop(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)


def open_shelf(harness, backend, *, size=(1100, 800), who="noyvj", hash_="", init=(), touch=False):
    scripts = list(init)
    if who:
        scripts.insert(0, "if (!localStorage.getItem('hub_bearer_token')) localStorage.setItem('hub_bearer_token', %s)"
                       % json.dumps(backend.tokens[who]))
    h = harness(size=size, init_scripts=scripts, touch=touch)
    h.context.route(API + "/**", backend.handle)
    h.context.route("https://image.tmdb.org/**", lambda route, request: route.fulfill(
        status=200, content_type="image/png", body=picture(request.url.rsplit("/", 1)[1]), headers=CORS))
    h.context.route("https://www.themoviedb.org/**", lambda route: route.fulfill(
        status=200, content_type="image/svg+xml",
        body='<svg xmlns="http://www.w3.org/2000/svg" width="110" height="14"><rect width="110" height="14" fill="#01b4e4"/></svg>'))
    h.goto("/shelf/index.html" + hash_)
    return h


@pytest.fixture
def backend():
    made = []

    def make(*flags):
        b = Backend(*flags)
        made.append(b)
        return b

    yield make
    for b in made:
        b.stop()


def card_title(page):
    return page.inner_text("#deck .card h3")


def ready(harness, backend, **kwargs):
    b = backend()
    h = open_shelf(harness, b, **kwargs)
    h.page.wait_for_selector("#deck .card[data-id]")
    return b, h, h.page


def saved(b, name):
    token = b.tokens["noyvj"]
    out = b.send({"method": "GET", "path": "/shelf/items?list=" + name,
                  "headers": {"authorization": "Bearer " + token}, "body": None})
    return json.loads(base64.b64decode(out["body"]))["items"]


def wait_saved(page, b, name, count):
    for _ in range(100):
        items = saved(b, name)
        if len(items) == count:
            return items
        page.wait_for_timeout(50)
    raise AssertionError(f"{name}: expected {count}, got {saved(b, name)}")


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def test_signed_out_and_other_accounts_see_nothing(harness, backend):
    b = backend()
    for who in (None, "someoneelse"):
        h = open_shelf(harness, b, who=who)
        h.page.wait_for_selector("#owner-gate")
        h.page.wait_for_timeout(500)
        assert h.page.is_hidden("#main") and h.page.is_hidden("#tabs")
        assert not [c for c in b.calls if c[1].startswith("/shelf")]
        assert h.page.get_attribute("#owner-gate a", "href") == "../index.html"


def test_the_feed_buttons_keys_stars_and_undo(harness, backend):
    b, h, page = ready(harness, backend)
    first = card_title(page)
    page.click('[data-action="seen"]')
    page.wait_for_selector("#rate-bar:not([hidden])")
    assert card_title(page) != first
    assert page.evaluate("(() => { const b = document.querySelector('#rate-bar');"
                         " return b.scrollWidth - b.clientWidth; })()") <= 0
    page.click('#rate-bar [aria-label="4 stars"]')
    page.wait_for_timeout(200)
    assert wait_saved(page, b, "seen", 1)[0]["stars"] == 4
    page.click('#rate-bar [aria-label="4 stars"]')          # again: half a star less
    page.wait_for_timeout(300)
    assert saved(b, "seen")[0]["stars"] == 3.5
    page.click("#rate-bar >> text=Done")
    assert page.is_hidden("#rate-bar")

    second = card_title(page)
    page.keyboard.press("ArrowLeft")
    wait_saved(page, b, "want", 1)
    page.keyboard.press("ArrowUp")
    wait_saved(page, b, "hidden", 1)
    page.wait_for_function("document.getElementById('toast').textContent.includes('Hidden for 30 days')")
    page.keyboard.press("n")
    wait_saved(page, b, "unsure", 1)

    before = card_title(page)
    page.click("#undo-btn")
    wait_saved(page, b, "unsure", 0)
    page.wait_for_function("t => document.querySelector('#deck .card h3').textContent !== t", arg=before)
    page.keyboard.press("u")
    wait_saved(page, b, "hidden", 0)
    page.keyboard.press("Backspace")
    wait_saved(page, b, "want", 0)
    assert card_title(page) == second
    assert h.errors == []


def test_buttons_on_the_details_side_count_as_swipes(harness, backend):
    b, h, page = ready(harness, backend, size=(375, 740))
    first = card_title(page)
    page.click("#deck .card-details")
    page.click("dialog#movie .back >> text=Seen it")
    page.wait_for_selector("dialog#movie", state="hidden")
    wait_saved(page, b, "seen", 1)
    second = card_title(page)
    assert second != first
    bar = page.locator("#rate-bar").bounding_box()             # asked without pushing the buttons away
    assert bar["y"] + bar["height"] <= page.locator("#deck .card").bounding_box()["y"] + 12
    page.click("#undo-btn")
    wait_saved(page, b, "seen", 0)
    page.wait_for_function("t => document.querySelector('#deck .card h3').textContent === t", arg=first)

    page.click('#tabs [data-view="search"]')                   # marked elsewhere: gone from the feed too
    page.fill("#q", first[:8])
    page.press("#q", "Enter")
    page.click("#search-results >> text=Seen it")
    wait_saved(page, b, "seen", 1)
    page.click('#tabs [data-view="discover"]')
    page.wait_for_function("t => document.querySelector('#deck .card h3').textContent === t", arg=second)
    assert h.errors == []


def test_dragging_the_card_swipes_right_left_and_up(harness, backend):
    b, h, page = ready(harness, backend, size=(390, 780))
    for dx, dy, name in ((200, 0, "seen"), (-200, 0, "want"), (0, -200, "hidden"), (30, 20, None)):
        title = card_title(page)
        box = page.locator("#deck .card .card-poster").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx, y + dy, steps=6)
        page.mouse.up()
        if name:
            wait_saved(page, b, name, 1)
        else:
            page.wait_for_timeout(300)
            assert card_title(page) == title          # a small drag does nothing
    assert h.errors == []


def test_the_star_prompt_fits_the_narrowest_phone(harness, backend):
    b, h, page = ready(harness, backend, size=(320, 640))
    page.click('[data-action="seen"]')
    page.wait_for_selector("#rate-bar:not([hidden])")
    bar = page.locator("#rate-bar").bounding_box()
    done = page.locator("#rate-bar >> text=Done").bounding_box()
    assert done["x"] + done["width"] <= bar["x"] + bar["width"] - 2


def test_a_hostile_title_is_only_text(harness, backend):
    b, h, page = ready(harness, backend)
    for _ in range(2):
        page.click('[data-action="seen"]')
    assert card_title(page).startswith("<img src=x")
    page.click('[data-action="seen"]')
    wait_saved(page, b, "seen", 3)
    page.click('#tabs [data-view="shelf"]')
    page.wait_for_selector(".spine")
    page.click('.spine[aria-label^="<img"]')
    page.wait_for_selector("dialog#movie[open]")
    page.wait_for_timeout(300)
    assert page.evaluate("window.pwned") is None and h.errors == []
    for script in ROOT.glob("shelf/*.js"):
        assert "innerHTML" not in script.read_text(encoding="utf-8"), script


def test_presets_region_and_a_saved_custom_filter(harness, backend):
    b, h, page = ready(harness, backend)
    page.wait_for_selector('[data-preset="horror"]')
    assert page.locator('[data-preset="hulu"]').count() == 1 and page.locator('[data-preset="stan"]').count() == 0
    page.click('[data-preset="horror"]')
    page.wait_for_function("document.querySelector('#deck .card .muted')?.textContent.includes('Horror')")
    assert any("genres=27" in path for _, path in b.calls)
    page.select_option("#region", "AU")
    assert page.locator('[data-preset="stan"]').count() == 1 and page.locator('[data-preset="hulu"]').count() == 0

    page.click("#custom-toggle")
    page.check('#f-genres input[value="35"]')
    page.fill("#f-from", "1980")
    page.fill("#f-to", "2015")
    page.fill("#f-person", "Robin")
    page.click('.lookup[data-kind="people"] .lookup-btn')
    page.click("text=Robin Example (Paper Lanterns)")
    page.select_option("#f-provider", "Stan")
    page.fill("#f-name", "Funny old ones")
    page.click("#f-save")
    page.wait_for_selector("[data-saved]")
    page.wait_for_function("document.querySelector('#deck .card .muted')?.textContent.includes('Comedy')")
    last = [path for _, path in b.calls if path.startswith("/shelf/feed")][-1]
    for part in ("genres=35", "year_from=1980", "year_to=2015", "person=7", "provider=Stan", "region=AU"):
        assert part in last
    page.reload()
    page.wait_for_selector('[data-saved][aria-pressed="true"]')   # the choice is remembered
    page.click('[aria-label="Delete the saved filter Funny old ones"]')
    page.wait_for_selector("[data-saved]", state="detached")
    assert h.errors == []


def test_search_to_watch_shelf_and_the_flip_card(harness, backend):
    b, h, page = ready(harness, backend)
    page.click('#tabs [data-view="search"]')
    page.fill("#q", "lanterns")
    page.press("#q", "Enter")
    page.wait_for_selector("#search-results .tile")
    page.click("#search-results >> text=Want")
    page.wait_for_selector("#search-results .badge")
    page.click('#tabs [data-view="want"]')
    page.wait_for_selector("#want-list h3 >> text=Paper Lanterns")
    page.click("#want-list >> text=Seen it")
    page.wait_for_function("document.getElementById('want-count').textContent === '0'")

    page.click('#tabs [data-view="shelf"]')
    page.wait_for_selector(".spine")
    page.wait_for_function("document.querySelector('.spine').textContent.includes('Paper Lanterns')")
    page.wait_for_timeout(2200)                                   # the poster colour is worked out and kept
    assert saved(b, "seen")[0]["spine_colour"].startswith("#")
    page.click(".spine")
    page.wait_for_selector("dialog#movie[open] .front img")
    assert page.get_attribute("dialog#movie .front img", "src") == "https://image.tmdb.org/t/p/w500/poster1.png"
    assert not page.evaluate("document.querySelector('.flip-inner').classList.contains('flipped')")
    page.click(".poster-turn")
    page.wait_for_selector(".avail [data-region='AU'] >> text=Stan")
    back = page.inner_text("dialog#movie .back")
    assert "Netflix" in back and "Sam Director" in back and "97 min" in back and "JustWatch" in back
    page.wait_for_timeout(700)
    page.click('dialog#movie .back [aria-label="5 stars"]')
    page.wait_for_function("document.querySelector('.spine').getAttribute('aria-label').includes('5 stars')")
    page.click("dialog#movie .back >> text=Remove")
    page.wait_for_selector("dialog#movie", state="hidden")
    page.wait_for_selector(".spine", state="detached")
    assert h.errors == []


def test_not_sure_and_hidden_lists(harness, backend):
    b, h, page = ready(harness, backend)
    page.click('[data-action="unsure"]')
    page.click('[data-action="hide"]')
    wait_saved(page, b, "hidden", 1)
    page.click('#tabs [data-view="more"]')
    # (rows are content-visibility: auto, so wait for the words rather than reading them at once)
    page.wait_for_selector("#hidden-list >> text=out of the feed until")
    page.wait_for_selector("#unsure-list >> text=out of the feed until")
    page.click("#hidden-list >> text=Unhide")
    wait_saved(page, b, "hidden", 0)
    page.wait_for_selector("#hidden-list >> text=Nothing hidden.")


def letterboxd_zip():
    head = "Date,Name,Year,Letterboxd URI"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("watched.csv", head + "\n2024-01-01,Paper Lanterns,1981,https://boxd.it/a\n"
                         "2024-01-02,Moon Ferry,1999,https://boxd.it/b\n2024-01-03,Nothing Like It,1990,https://boxd.it/c\n")
        archive.writestr("watchlist.csv", head + "\n2024-01-04,Harbour Lights,1984,https://boxd.it/d\n")
    return buffer.getvalue()


def test_importing_from_letterboxd_and_exporting(harness, backend):
    b = backend()
    h = open_shelf(harness, b, hash_="#more")
    page = h.page
    page.wait_for_selector("#view-more:not([hidden])")
    page.set_input_files("#import-file", {"name": "letterboxd-me.zip", "mimeType": "application/zip", "buffer": letterboxd_zip()})
    page.wait_for_selector("#unmatched li >> text=Nothing Like It")
    page.wait_for_function("document.getElementById('import-status').textContent.includes('2 matched')")
    assert len(saved(b, "seen")) == 1 and len(saved(b, "want")) == 1
    moon = page.locator("#unmatched li", has_text="Moon Ferry")       # the year is wrong on purpose
    moon.locator("text=Find").click()
    moon.locator("text=Moon Ferry (1987)").click()
    wait_saved(page, b, "seen", 2)
    page.locator("#unmatched li", has_text="Nothing Like It").locator("text=Skip").click()
    page.wait_for_function("!document.getElementById('unmatched').children.length")
    with page.expect_download() as info:
        page.click("#export-btn")
    assert info.value.suggested_filename == "movie-shelf.json"
    data = json.loads(Path(info.value.path()).read_text(encoding="utf-8"))
    assert len(data["items"]) == 3 and len(data["import_rows"]) == 4
    assert h.errors == []


def test_without_a_key_the_page_says_so_and_the_lists_work(harness, backend):
    b = backend("--no-key")
    b.send({"seed": 3})
    h = open_shelf(harness, b)
    page = h.page
    page.wait_for_selector("#key-notice:not([hidden])")
    assert "TMDB_API_KEY" in page.inner_text("#key-notice")
    assert "needs the TMDB key" in page.inner_text("#deck")
    assert page.is_disabled('[data-action="seen"]')
    page.click('#tabs [data-view="shelf"]')
    page.wait_for_selector(".spine")
    page.click(".spine")
    page.click(".poster-turn")
    page.wait_for_function("document.querySelector('dialog#movie .back').textContent.includes('TMDB key is not set yet')")
    page.click("dialog#movie .back >> text=Close")
    page.click('#tabs [data-view="more"]')
    page.set_input_files("#import-file", {"name": "watched.csv", "mimeType": "text/csv",
                                          "buffer": b"Date,Name,Year,Letterboxd URI\n2024-01-01,X,1999,https://boxd.it/z\n"})
    page.wait_for_function("document.getElementById('import-status').textContent.includes('once the TMDB key is set')")
    assert page.is_disabled("#import-run")
    assert h.errors == []


def test_two_thousand_films_stay_quick(harness, backend):
    b = backend()
    b.send({"seed": 2000})
    h = open_shelf(harness, b, size=(375, 740), hash_="#shelf", touch=True)
    page = h.page
    page.wait_for_function("document.querySelectorAll('.spine').length === 2000", timeout=15000)
    assert page.inner_text("#shelf-count") == "2000" and overflow(page) == 0
    start = time.time()
    page.select_option("#shelf-sort", "stars")
    page.wait_for_function("document.querySelector('.spine').getAttribute('aria-label').includes('5 stars')")
    assert time.time() - start < 3
    start = time.time()
    page.fill("#shelf-find", "film 1234")
    page.wait_for_function("document.querySelectorAll('.spine').length === 1")
    assert time.time() - start < 3
    page.fill("#shelf-find", "")
    page.wait_for_function("document.querySelectorAll('.spine').length === 2000")
    page.mouse.wheel(0, 20000)
    page.wait_for_timeout(400)
    box = page.locator(".spine").first.bounding_box()
    assert box["width"] >= 44 and h.errors == []


@pytest.mark.parametrize("width", [320, 375, 1280])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_nothing_scrolls_sideways_and_targets_are_big_enough(harness, backend, width, theme):
    b, h, page = ready(harness, backend, size=(width, 740), init=["localStorage.setItem('theme','%s')" % theme])
    page.click('[data-action="seen"]')
    page.click('[data-action="want"]')
    page.click('[data-action="hide"]')
    wait_saved(page, b, "hidden", 1)
    page.click("#custom-toggle")
    page.wait_for_selector("#f-genres input")
    for view in ("discover", "search", "want", "shelf", "more"):
        page.click(f'#tabs [data-view="{view}"]')
        if view == "search":
            page.fill("#q", "a")
            page.press("#q", "Enter")
            page.wait_for_selector("#search-results .tile")
        page.wait_for_timeout(150)
        assert overflow(page) == 0, view
        small = page.eval_on_selector_all(
            "main button, #tabs button, header button, header a, main select, main input:not([type=checkbox])",
            "els => els.filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height &&"
            " !e.classList.contains('link') && (r.height < 43.5 || r.width < 30); }).map(e => e.outerHTML.slice(0, 90))")
        assert small == [], view
    assert page.is_visible(".credits") and "not endorsed or certified by TMDB" in page.inner_text(".credits")
    assert "JustWatch" in page.inner_text(".credits")
    assert h.errors == []


@pytest.mark.parametrize("width,height", [(320, 640), (375, 740)])
def test_a_phone_shows_the_card_and_every_swipe_button_without_scrolling(harness, backend, width, height):
    b, h, page = ready(harness, backend, size=(width, height))
    page.wait_for_selector('[data-preset="popular"]')
    nav_top = page.locator("#tabs").bounding_box()["y"]
    for selector in ("#deck .card", '[data-action="seen"]', '[data-action="unsure"]', "#undo-btn"):
        box = page.locator(selector).bounding_box()
        assert box["y"] + box["height"] <= nav_top + 1, (selector, box, nav_top)
    assert page.evaluate("getComputedStyle(document.querySelector('a.back')).transform") == "none"


def test_the_page_is_private_and_has_no_ads():
    html = (ROOT / "shelf" / "index.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex, nofollow"' in html and "ad-bar" not in html and "adsbygoogle" not in html
    for name in ("sitemap.xml", "robots.txt", "index.html", "script.js", "manifest.json"):
        assert "shelf/" not in (ROOT / name).read_text(encoding="utf-8"), name
    worker = (ROOT / "sw.js").read_text(encoding="utf-8")
    assert '"shelf/' not in worker                            # never precached
    assert 'new URL("./shelf/", self.location.href)' in worker  # and left to the browser, not cached


def test_swiping_never_waits_for_a_slow_server(harness, backend):
    b, h, page = ready(harness, backend, size=(390, 780))
    held = []

    def stall(route, request):
        if request.method == "POST":
            held.append((route, request))      # no answer until the test lets it go
        else:
            b.handle(route, request)

    h.context.route(API + "/shelf/actions", stall)
    titles = [card_title(page)]
    for _ in range(4):
        page.click('[data-action="seen"]')
        titles.append(card_title(page))
    page.wait_for_timeout(200)
    assert len(set(titles)) == 5               # every card moved on
    assert len(held) == 4                      # all four sent at once, none queued behind another
    assert titles[3] in page.inner_text("#rate-bar")     # the star row is for the film just swiped
    page.click('#rate-bar [aria-label="5 stars"]')       # pressed before its save has finished
    page.click("#undo-btn")                              # and undo answers at once too
    assert card_title(page) == titles[3]
    for route, request in held:
        b.handle(route, request)
    wait_saved(page, b, "seen", 3)
    assert {m["title"] for m in saved(b, "seen")} == set(titles[:3])
