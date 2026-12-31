"""RES-4: resident.html (Ohm's owner-only page) and its link in the owner menu.

Real pages in headless Chromium, the backend answered by the test (the harness routes the live API to nothing else):
the signed-in owner state, the empty state, a failure state, a partly failing state, a gated (non-owner) visitor,
the three mood bars with words, favourite/grudge/dislikes, the diary newest first with paging, the memories list,
the usage line, the empty Wishes container, both viewports, both themes, no horizontal scroll, 44px targets and
no console errors. Also: the Resident link appears in the hub's owner menu for the owner only, and the page is in
no sitemap, no hub page and no robots output."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOKEN = "localStorage.setItem('hub_bearer_token', 'test-token');"
SEEN = "localStorage.setItem('hub-onboarding-seen','1');localStorage.setItem('tutorial-seen:hub','1');"
SIZES = [(1440, 900), (360, 740)]


def state_note():
    return {"version": 1, "updated": "2026-12-23T10:00:00+00:00", "character": "ohm", "style": "optimizer",
            "moods": {"boredom": 0.1, "curiosity": 0.5, "attachment": 0.9},
            "biases": {"favourite": {"game": "signal", "strength": 0.8},
                       "grudge": {"key": "corner", "label": "the top-left corner of the grid", "strength": 0.4},
                       "dislikes": [{"key": "sum7", "label": "any sum of 7", "strength": 0.2},
                                    {"key": "odd", "label": "an odd-numbered ping", "strength": 0.9}]},
            "memories": [{"id": "m0001", "text": "Beat par on daily_easy: 5 pings against par 6.", "game": "signal", "created": "2026-12-22T09:00:00+00:00", "pinned": False},
                         {"id": "m0002", "text": "<b>Met</b> a sum of 7 while playing practice.", "game": "signal", "created": "2026-12-23T09:00:00+00:00", "pinned": True}],
            "counters": {"memory": 2, "wakes": 3}, "history": {"sessions": 3}, "wish": None}


def diary_note(count=3):
    entries = []
    for i in range(count):
        entries.append({"id": "d%03d" % i, "date": "2026-11-%02d" % (1 + i % 28), "wake": 1 + i % 2,
                        "text": "Entry number %d.\nTallies: pings 5, par 6." % i,
                        "mood": {"boredom": 0.1, "curiosity": 0.5, "attachment": 0.9}})
    return {"version": 1, "updated": "2026-11-03", "entries": entries}


def usage_note():
    return {"version": 1, "updated": "x", "records": [
        {"kind": "wake", "at": "2026-12-22T09:00:00+00:00", "mode": "daily_easy", "calls": 12, "moves": 11, "seconds": 0.25, "won": True},
        {"kind": "refused", "at": "2026-12-22T09:30:00+00:00"},
        {"kind": "wake", "at": "2026-12-23T10:05:00+00:00", "mode": "daily_hard", "calls": 20, "moves": 19, "seconds": 0.5, "won": False}]}


def open_page(harness, *, size=(1440, 900), owner=True, token=True, state=None, diary=None, usage=None, status=200,
              theme=None, scripts=()):
    h = harness(size=size, init_scripts=[TOKEN if token else "", *(["localStorage.setItem('theme','%s')" % theme] if theme else []), *scripts])
    h.api_responses[("GET", "/users/me")] = (200, {"username": "noyvj" if owner else "someone", "id": 1})
    for key, value in (("state", state), ("diary", diary), ("usage", usage), ("dreams", None), ("wish", None), ("requests", None), ("owner", None)):
        h.api_responses[("GET", "/owner/notes/resident-" + key)] = (status, {"key": key, "value": value, "updated_at": None} if status == 200 else {"detail": "x"})
    page = h.goto("/resident.html")
    return h, page


def full(harness, **kw):
    kw.setdefault("state", state_note())
    kw.setdefault("diary", diary_note())
    kw.setdefault("usage", usage_note())
    h, page = open_page(harness, **kw)
    page.wait_for_selector("#content:not([hidden])")
    return h, page


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


# ------------------------------------------------------------------------------------------------ the owner sees everything

@pytest.mark.parametrize("size", SIZES)
def test_owner_sees_moods_likes_diary_memories_usage_and_an_empty_wishes_container(harness, size):
    h, page = full(harness, size=size)
    moods = page.eval_on_selector_all("#moods li", "els => els.map(e => e.innerText.replace(/\\s+/g, ' '))")
    assert len(moods) == 3
    assert moods[0].startswith("Boredom low, 10 percent") and moods[1].startswith("Curiosity middling, 50 percent") and moods[2].startswith("Attachment high, 90 percent")
    widths = page.eval_on_selector_all("#moods .fill", "els => els.map(e => e.style.width)")
    assert widths == ["10%", "50%", "90%"]
    meter = page.get_attribute("#moods li:nth-child(3) .track", "aria-valuenow")
    assert meter == "90" and page.get_attribute("#moods li:nth-child(3) .track", "role") == "meter"
    likes = page.inner_text("#likes")
    assert "signal (strong)" in likes and "the top-left corner of the grid (moderate)" in likes
    assert "any sum of 7 (mild)" in likes and "an odd-numbered ping (strong)" in likes
    assert page.inner_text("#usage-line") == "Wakes: 2. Calls: 32. Moves: 30. Seconds: 0.8. Last wake: 2026-12-23 10:05 UTC (the hard daily, lost)."
    assert page.locator("#memories li").count() == 2
    assert page.inner_text("#memories li:first-child").startswith("<b>Met</b>")      # shown as text, newest first
    assert page.locator("#memories b").count() == 0
    assert page.is_visible("#wishes") and page.inner_text("#wishes-body") == "No wish waiting."
    assert page.is_hidden("#empty") and page.is_hidden("#problem")
    assert no_sideways_scroll(page)
    assert h.errors == [] and [m for m in h.console if m[0] == "error"] == []


def test_the_diary_is_newest_first_with_date_and_text_and_a_mood_line(harness):
    h, page = full(harness, diary=diary_note(3))
    heads = page.eval_on_selector_all("#diary article h3", "els => els.map(e => e.innerText)")
    assert [x.split(",")[0] for x in heads] == ["2026-11-03", "2026-11-02", "2026-11-01"]
    assert "Entry number 2." in page.inner_text("#diary article:first-child .text")
    assert page.inner_text("#diary article:first-child .entry-mood") == "Mood then: boredom low, curiosity middling, attachment high."
    assert page.inner_text("#diary-count") == "(3 entries)"
    assert page.is_hidden("#more-diary")
    assert page.get_attribute("#diary article:first-child time", "datetime") == "2026-11-03"


def test_a_long_diary_shows_twenty_and_pages_back_by_keyboard(harness):
    h, page = full(harness, diary=diary_note(45))
    assert page.locator("#diary article").count() == 20
    assert page.inner_text("#more-diary") == "Show 20 older entries"
    page.focus("#more-diary")
    page.keyboard.press("Enter")
    assert page.locator("#diary article").count() == 40
    assert page.inner_text("#more-diary") == "Show 5 older entries"
    page.click("#more-diary")
    assert page.locator("#diary article").count() == 45 and page.is_hidden("#more-diary")


def test_hostile_or_malformed_fields_are_ignored_and_never_become_html(harness):
    state = state_note()
    state["moods"] = {"boredom": "x", "curiosity": 7, "attachment": -3}
    state["memories"] = ["junk", {"text": 5}, {"id": "m9", "text": "<img src=x onerror=alert(1)>"}]
    diary = {"entries": [5, {"text": "<script>window.pwned=1</script>", "date": "2026-01-01", "id": "z"}, {"id": "q"}]}
    h, page = full(harness, state=state, diary=diary, usage={"records": "nope"})
    assert page.evaluate("window.pwned") is None
    assert page.locator("#diary script, #memories img").count() == 0
    assert page.inner_text("#diary .text") == "<script>window.pwned=1</script>"
    widths = page.eval_on_selector_all("#moods .fill", "els => els.map(e => e.style.width)")
    assert widths == ["0%", "100%", "0%"]
    assert page.inner_text("#usage-line") == "No wakes logged yet."
    assert h.errors == []


# ------------------------------------------------------------------------------------------------ empty and failure states

@pytest.mark.parametrize("size", SIZES)
def test_empty_state_before_ohm_has_woken(harness, size):
    h, page = open_page(harness, size=size)       # all three notes answer value: null
    page.wait_for_selector("#empty:not([hidden])")
    assert page.inner_text("#empty h2") == "Ohm has not woken yet"
    assert page.is_hidden("#content") and page.is_hidden("#problem")
    assert no_sideways_scroll(page)
    assert h.errors == [] and [m for m in h.console if m[0] == "error" and "404" not in m[1]] == []


@pytest.mark.parametrize("size", SIZES)
def test_failure_state_when_the_server_errors_and_the_retry_works(harness, size):
    h, page = open_page(harness, size=size, status=500)
    page.wait_for_selector("#problem:not([hidden])")
    text = page.inner_text("#problem")
    assert "Could not load Ohm's notes" in text and "resident-state (500)" in text
    assert page.is_hidden("#content") and page.is_hidden("#empty")
    assert page.get_attribute("#problem", "role") == "alert"
    assert no_sideways_scroll(page)
    for key, value in (("state", state_note()), ("diary", diary_note()), ("usage", usage_note())):
        h.api_responses[("GET", "/owner/notes/resident-" + key)] = (200, {"value": value})
    page.click("#retry-btn")
    page.wait_for_selector("#content:not([hidden])")
    assert page.is_hidden("#problem")
    assert h.errors == []


def test_one_note_failing_still_shows_the_others_and_says_which(harness):
    h, page = open_page(harness, state=state_note(), diary=diary_note(), usage=None)
    h.api_responses[("GET", "/owner/notes/resident-usage")] = (500, {"detail": "x"})
    page.click("#refresh-btn")
    page.wait_for_function("document.getElementById('status').textContent.includes('Some notes could not be loaded')")
    assert "resident-usage (500)" in page.inner_text("#status")
    assert page.is_visible("#content") and page.locator("#moods li").count() == 3


def test_no_token_keeps_the_page_locked_and_makes_no_note_request(harness):
    h, page = open_page(harness, token=False)
    page.wait_for_selector("#owner-gate")
    assert "Sign in" in page.inner_text("#owner-gate")
    assert page.evaluate("document.documentElement.classList.contains('owner-locked')") is True
    assert [c for c in h.api_calls if "/owner/notes/" in c[1]] == []


def test_a_signed_in_non_owner_never_sees_the_page_or_fetches_anything_private(harness):
    h, page = open_page(harness, owner=False, state=state_note(), diary=diary_note(), usage=usage_note())
    page.wait_for_selector("#owner-gate")
    assert "only for the owner account" in page.inner_text("#owner-gate")
    assert page.evaluate("document.documentElement.classList.contains('owner-locked')") is True
    assert page.evaluate("getComputedStyle(document.querySelector('main')).display") == "none"
    page.wait_for_timeout(300)
    assert [c for c in h.api_calls if "/owner/notes/" in c[1]] == []
    assert page.evaluate("document.getElementById('content').hidden") is True


# ------------------------------------------------------------------------------------------------ accessibility and themes

@pytest.mark.parametrize("theme", ["dark", "light"])
@pytest.mark.parametrize("size", SIZES)
def test_both_themes_and_viewports_have_no_sideways_scroll_and_readable_contrast(harness, size, theme):
    h, page = full(harness, size=size, theme=theme, diary=diary_note(25))
    assert page.evaluate("document.documentElement.dataset.theme") == theme
    assert no_sideways_scroll(page)
    ratio = page.evaluate("""() => {
      const lum = (c) => { const v = c.match(/\\d+(\\.\\d+)?/g).slice(0, 3).map(Number).map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
      const check = (sel) => { const e = document.querySelector(sel), cs = getComputedStyle(e);
        let bg = null; for (let n = e; n && !bg; n = n.parentElement) { const b = getComputedStyle(n).backgroundColor; if (!/rgba\\(.*, 0\\)|transparent/.test(b)) bg = b; }
        const a = lum(cs.color), b = lum(bg); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
      return Math.min(check('#diary .text'), check('.mood-name'), check('.mood-word'), check('#usage-line'), check('#status'));
    }""")
    assert ratio >= 4.5
    assert h.errors == []


def test_targets_are_44px_the_page_has_landmarks_and_headings_in_order(harness):
    h, page = full(harness, diary=diary_note(45), size=(360, 740))
    for sel in ("#refresh-btn", "a.back", "#more-diary"):
        box = page.locator(sel).bounding_box()
        assert box["height"] >= 44 - 0.5 and box["width"] >= 44 - 0.5, sel
    assert page.locator("main").count() == 1 and page.locator("header").count() == 1
    assert page.locator("h1").count() == 1
    heads = page.eval_on_selector_all("main h2", "els => els.filter(e => e.offsetParent).map(e => e.innerText.replace(/\\s+\\(.*/, ''))")
    assert heads == ["Wish", "Requests", "Mood", "Favourite, grudge and dislikes", "Usage", "Dream journal", "Game catalogue", "Diary", "Memories"]
    assert page.get_attribute("#status", "role") == "status"
    assert page.get_attribute(".skip", "href") == "#main"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    # a bar is never the only signal: every mood row has its word and a percentage as text
    for text in page.eval_on_selector_all("#moods .mood-word", "els => els.map(e => e.textContent)"):
        assert re.search(r"(low|middling|high), \d+ percent", text)


def test_the_page_has_no_animation_or_transition(harness):
    css = (ROOT / "resident.css").read_text(encoding="utf-8")
    assert "animation" not in css and "transition" not in css and "@keyframes" not in css
    assert "[hidden] { display: none !important; }" in css


# ------------------------------------------------------------------------------------------------ the owner menu link

def hub(harness, *, owner=True, token=True):
    h = harness(init_scripts=[SEEN, TOKEN if token else ""])
    h.api_responses[("GET", "/ratings-summary")] = (200, {"games": {}})
    h.api_responses[("GET", "/users/me")] = (200, {"username": "noyvj" if owner else "someone", "id": 1})
    page = h.goto("/index.html")
    page.wait_for_selector(".game-row, .title-card")
    return h, page


def test_the_owner_menu_lists_resident_between_ideas_and_the_tracker(harness):
    h, page = hub(harness)
    page.wait_for_selector("#owner-nav")
    links = page.eval_on_selector_all("#owner-nav a", "els => els.map(e => [e.textContent, e.getAttribute('href')])")
    assert links == [["Admin", "admin.html"], ["Ideas answer sheet", "ideas.html"], ["Resident (Ohm)", "resident.html"],
                     ["Movie shelf", "shelf/index.html"], ["Warframe tracker", "warframe_build_tracker/index.html"]]
    assert h.errors == []


@pytest.mark.parametrize("owner,token", [(False, True), (True, False)])
def test_the_resident_link_is_absent_for_everyone_else(harness, owner, token):
    h, page = hub(harness, owner=owner, token=token)
    page.wait_for_timeout(300)
    assert page.locator("#owner-nav").count() == 0
    assert "resident.html" not in page.content()


# ------------------------------------------------------------------------------------------------ not listed anywhere public

def test_the_page_is_noindex_gated_first_and_listed_nowhere_public():
    html = (ROOT / "resident.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex, nofollow"' in html
    assert re.findall(r'<script[^>]*\bsrc="([^"]+)"', html)[0] == "shared/owner-gate.js"
    assert "<style" not in html and not re.search(r"<script(?![^>]*\bsrc=)", html)     # no inline script or style block
    for name in ("sitemap.xml", "robots.txt", "manifest.json", "script.js", "index.html", "style.css", "whats-new.html", "roadmap.html"):
        path = ROOT / name
        if path.exists():
            assert "resident.html" not in path.read_text(encoding="utf-8"), name
    for page in list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*/index.html")):
        if page.name != "resident.html":
            assert "resident.html" not in page.read_text(encoding="utf-8"), page
    assert "resident" not in json.dumps(json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))).lower()
