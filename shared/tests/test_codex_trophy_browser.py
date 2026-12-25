"""The Site Codex (QI-42) and Trophy Room (QI-43) pages in headless Chromium with the backend mocked. Both
read only things that already exist (achievement lists, sources.json, saves, this browser's play log)."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIET = "localStorage.setItem('hub-onboarding-seen','1'); localStorage.setItem('tutorial-seen:hub','1')"
SIGNED_IN = QUIET + ";localStorage.setItem('hub_bearer_token','tok')"


def catalog(game):
    return json.loads((ROOT / "games" / game / "achievements.json").read_text())["achievements"]


def chapter_size(game):
    data = json.loads((ROOT / "games" / game / "sources.json").read_text())
    return 1 + len(data["research"]) + len(data["inspiration"])


def play(slug, seconds):
    log = json.dumps({"days": {"2026-10-01": {"s": seconds, "n": 1}}, "hours": [0] * 24})
    return f"localStorage.setItem('last-played:{slug}', String(Date.now())); localStorage.setItem('play-log:{slug}', {json.dumps(log)})"


def save(game, ids, when="2026-10-09T10:00:00", **extra):
    return {"game_id": game, "updated_at": when, "save_data": {"achievements_earned": ids, **extra}}


def open_page(harness, path, *init, saves=None, size=(1440, 900), media=None):
    h = harness(init_scripts=list(init), size=size, media=media) if media else harness(init_scripts=list(init), size=size)
    if saves is not None:
        h.api_responses[("GET", "/users/me/saves")] = saves if isinstance(saves, tuple) else (200, saves)
    h.goto(path)
    ready = "#codex-chapters li" if "codex" in path else "#trophy-room:not([hidden])"
    h.page.wait_for_selector(ready)
    return h


def chapter(h, slug):
    return h.page.evaluate("(s) => { const d = document.getElementById(s); return d && [Number(d.dataset.filled), Number(d.dataset.total)]; }", slug)


def test_codex_new_visitor_has_nothing_filled_and_nothing_leaks(harness):
    h = open_page(harness, "/codex.html", QUIET)
    assert h.page.inner_text("#codex-summary").startswith("0 of ")
    assert chapter(h, "tide") == [0, chapter_size("tide")]
    h.page.click("#tide summary")
    h.page.wait_for_function("document.querySelector('#tide .codex-locked')?.textContent.includes('once')")
    text = h.page.inner_text("#tide")
    assert "Play Tide once" in text and "NOAA" not in text
    assert h.errors == []


def test_codex_fills_from_play_time_and_opens_entries_in_order(harness):
    h = open_page(harness, "/codex.html", QUIET, play("tide", 11 * 60))
    assert chapter(h, "tide")[0] == 3  # opened, plus one per five minutes
    assert h.page.evaluate("document.querySelector('#codex-chapters details').id") == "tide"
    h.page.click("#tide summary")
    h.page.wait_for_selector("#tide .codex-entry")
    assert h.page.locator("#tide .codex-entry").count() == 3
    assert "Understanding Ocean Acidification" in h.page.inner_text("#tide")
    h.page.wait_for_function("document.querySelector('#tide .codex-locked')?.textContent.includes('about 4 more minutes')")
    assert h.page.get_attribute("#tide .codex-link", "rel") == "noopener noreferrer"


def test_codex_all_achievements_fill_a_whole_chapter_and_stay_filled(harness):
    ids = [a["id"] for a in catalog("tide")]
    h = open_page(harness, "/codex.html", SIGNED_IN, saves=[save("tide", ids)])
    n = chapter_size("tide")
    assert chapter(h, "tide") == [n, n]
    h.api_responses[("GET", "/users/me/saves")] = (200, [])
    h.page.reload()
    h.page.wait_for_selector("#codex-chapters li")
    assert chapter(h, "tide") == [n, n]


def test_codex_share_of_achievements_and_filters(harness):
    ids = [a["id"] for a in catalog("canopy")]
    half = ids[: len(ids) // 2]
    h = open_page(harness, "/codex.html", SIGNED_IN, saves=[save("canopy", half)])
    n = chapter_size("canopy")
    assert chapter(h, "canopy")[0] == 1 + math.ceil((n - 1) * len(half) / len(ids))
    h.page.click('#codex-controls button[data-show="started"]')
    assert h.page.locator("#codex-chapters > li").count() == 1
    h.page.click('#codex-controls button[data-show="closed"]')
    assert h.page.locator("#canopy").count() == 0


def test_codex_unreadable_saves_and_broken_store_are_survived(harness):
    h = open_page(harness, "/codex.html", SIGNED_IN, "localStorage.setItem('codex-filled:v1','{nope')", saves=(500, {"detail": "x"}))
    assert "could not be read" in h.page.inner_text("#codex-note")
    assert h.errors == []


def test_trophy_room_signed_out_shows_badges_and_empty_shelves(harness):
    badge = json.dumps({"version": 1, "badges": [{"id": "halloween-2026", "label": "Lantern night", "earned_at": "2026-10-31"}]})
    h = open_page(harness, "/trophy-room.html", QUIET, f"localStorage.setItem('event_badges_v1', {json.dumps(badge)})")
    assert "1 thing on display" in h.page.inner_text("#trophy-summary")
    assert h.page.locator("#tr-badges .tr-model").count() == 1
    assert h.page.get_by_role("button", name="Lantern night").count() == 1
    assert "Sign in on the hub" in h.page.inner_text("#trophy-note")
    assert h.page.locator("#tr-shelves .tr-model").count() == 0 and h.page.locator("#tr-shelves .tr-ghosts").count() == 1
    assert h.errors == []


def test_trophy_room_stands_one_model_per_earned_thing_across_saves(harness):
    tide = [a["id"] for a in catalog("tide")]
    canopy = [a["id"] for a in catalog("canopy")]
    saves = [save("tide", tide), save("canopy", canopy[:2], "2026-10-01T00:00:00"),
             save("canopy", canopy[1:3] + ["not-a-real-id"], "2026-10-02T00:00:00")]
    h = open_page(harness, "/trophy-room.html", SIGNED_IN, saves=saves)
    assert h.page.locator("#shelf-canopy .tr-model").count() == 3
    assert h.page.locator("#shelf-tide .tr-model").count() == len(tide)
    assert h.page.locator("#tr-cups .tr-model").count() == 1
    assert f"Canopy: 3 of {len(canopy)}" in h.page.inner_text("#shelf-canopy h3")
    first = catalog("canopy")[0]
    h.page.locator("#shelf-canopy .tr-model").first.click()
    assert h.page.inner_text("#shelf-canopy .tr-caption") == f"{first['label']}: {first['description']}"


def test_trophy_shelf_is_one_tab_stop_with_arrow_keys_and_a_list_view(harness):
    ids = [a["id"] for a in catalog("canopy")][:4]
    h = open_page(harness, "/trophy-room.html", SIGNED_IN, saves=[save("canopy", ids)])
    assert h.page.evaluate("[...document.querySelectorAll('#shelf-canopy .tr-model')].map(b => b.tabIndex)") == [0, -1, -1, -1]
    h.page.focus("#shelf-canopy .tr-model")
    h.page.keyboard.press("ArrowRight")
    h.page.keyboard.press("End")
    h.page.keyboard.press("Enter")
    assert h.page.inner_text("#shelf-canopy .tr-caption").startswith(catalog("canopy")[3]["label"])
    h.page.click("#trophy-list-toggle")
    assert h.page.get_attribute("#trophy-list-toggle", "aria-pressed") == "true"
    assert h.page.is_visible("#shelf-canopy .tr-name >> nth=0")


def test_both_pages_fit_a_320px_screen_in_both_themes(harness):
    ids = [a["id"] for a in catalog("trade-empire")]
    for theme in ("dark", "light"):
        for path in ("/codex.html", "/trophy-room.html"):
            h = open_page(harness, path, SIGNED_IN, f"localStorage.setItem('theme','{theme}')",
                          saves=[save("trade-empire", ids)], size=(320, 640))
            if "codex" in path:
                h.page.click("#trade-empire summary")
            assert h.page.evaluate("document.documentElement.scrollWidth") <= 320, (theme, path)
            assert h.errors == []


def test_hub_menu_links_to_both_pages(harness):
    h = harness(init_scripts=[QUIET])
    h.goto("/index.html")
    for href in ("codex.html", "trophy-room.html"):
        assert h.page.locator(f"#nav-me a[href='{href}']").count() == 1


def test_codex_does_not_promise_minutes_for_a_game_that_records_no_play(harness):
    h = harness(init_scripts=[QUIET])
    h.pages["/games/tide/index.html"] = "<!doctype html><title>x</title>"
    h.goto("/codex.html")
    h.page.wait_for_selector("#codex-chapters li")
    h.page.click("#tide summary")
    h.page.wait_for_function("document.querySelector('#tide .codex-locked')?.textContent.includes('does not record play')")
