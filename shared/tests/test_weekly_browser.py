"""Z-6, the weekly hub-wide challenge, in headless Chromium: shared/weekly.js (the pick is a pure function of the UTC date and
agrees with Python's isocalendar for four years of days; the schedule is cleaned; this device's record), the card a game shows
(labelled, keyboard reachable, 44 px targets, calm wording, light theme, no sideways scroll at 360 px) and the hub's weekly card
(hub-weekly.js, one script tag in the hub page)."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import ROOT, page_html  # noqa: E402

SCHEDULE = json.loads((ROOT / "shared" / "weekly-schedule.json").read_text(encoding="utf-8"))
PAGE = page_html("<style>body{margin:0;padding:12px;font-family:system-ui}</style>", "<h1>Game</h1><script src=\"/shared/weekly.js\"></script>")
FIXED = {"version": 1, "anchor": "2026-12-21", "rotation": [
    {"game": "alpha", "modifier": "alpha_one", "title": "Alpha: one", "rules": "Rule one.", "done_when": "Done one.", "minutes": 30},
    {"game": "beta", "modifier": "beta_two", "title": "Beta: two", "rules": "Rule two.", "done_when": "Done two.", "minutes": 60},
    {"game": "gamma", "modifier": "gamma_three", "title": "Gamma: three", "rules": "Rule three.", "done_when": "Done three.", "minutes": 90},
]}


TODAY = "2026-12-23T12:00:00Z"


def open_page(harness, **kw):
    h = harness(**kw)
    h.pages["/t.html"] = PAGE
    h.page.clock.set_fixed_time(TODAY)    # inside FIXED's first week, whatever day the tests are run
    h.goto()
    return h


def test_the_iso_week_agrees_with_python_for_four_years_of_days(harness):
    h = open_page(harness)
    days = [date(2025, 1, 1) + timedelta(days=i) for i in range(1461)]
    got = h.page.evaluate("(days) => days.map((d) => NoyvjWeekly.isoWeek(d).id)", [d.isoformat() for d in days])
    want = ["%d-W%02d" % d.isocalendar()[:2] for d in days]
    assert got == want
    one = h.page.evaluate("NoyvjWeekly.isoWeek('2026-12-23')")
    assert one == {"id": "2026-W52", "start": "2026-12-21", "end": "2026-12-27"}
    assert h.page.evaluate("[NoyvjWeekly.isoWeek('nope'), NoyvjWeekly.isoWeek('2026-02-30'), NoyvjWeekly.isoWeek(null)]") == [None, None, None]


def test_the_pick_is_a_pure_function_of_the_utc_date_and_the_same_for_everyone(harness):
    h = open_page(harness)
    h.page.evaluate("(s) => { window.S = NoyvjWeekly.sanitizeSchedule(s); }", FIXED)
    picks = h.page.evaluate("""() => ['2026-12-21', '2026-12-23', '2026-12-27', '2026-12-28', '2027-01-03', '2027-01-04', '2027-01-11'].map((d) => NoyvjWeekly.pick(S, d).modifier)""")
    assert picks == ["alpha_one", "alpha_one", "alpha_one", "beta_two", "beta_two", "gamma_three", "alpha_one"]
    # a Date at any hour of the same UTC day, in any time zone, gives the same pick
    same = h.page.evaluate("""() => ['2026-12-23T00:00:00Z', '2026-12-23T23:59:59Z', '2026-12-23T12:00:00+13:00', '2026-12-23T12:00:00-11:00']
        .map((t) => NoyvjWeekly.pick(S, new Date(t)).week)""")
    assert same == ["2026-W52", "2026-W52", "2026-W52", "2026-W52"]
    before = h.page.evaluate("[NoyvjWeekly.pick(S, '2026-12-20').modifier, NoyvjWeekly.pick(S, '2026-12-13').modifier, NoyvjWeekly.pick(S, '2020-01-01').modifier]")
    assert before == ["gamma_three", "beta_two", before[2]] and before[2] in {"alpha_one", "beta_two", "gamma_three"}
    assert h.page.evaluate("NoyvjWeekly.next(S, '2026-12-23').modifier") == "beta_two"
    assert h.page.evaluate("[NoyvjWeekly.pick(null, '2026-12-23'), NoyvjWeekly.pick(S, 'bad'), NoyvjWeekly.pick({rotation: []}, '2026-12-23')]") == [None, None, None]


def test_the_real_schedule_loads_cleaned_and_every_week_of_a_year_picks_a_listed_entry(harness):
    h = open_page(harness)
    loaded = h.page.evaluate("async () => (await NoyvjWeekly.load()).rotation.length")
    assert loaded == len(SCHEDULE["rotation"])
    mods = h.page.evaluate("""() => { const out = []; for (let i = 0; i < 60; i++) {
        const d = NoyvjWeekly.addDays('2026-12-21', 7 * i); out.push(NoyvjWeekly.current(d).modifier); } return out; }""")
    assert mods[:len(SCHEDULE["rotation"])] == [e["modifier"] for e in SCHEDULE["rotation"]]
    assert mods[len(SCHEDULE["rotation"]):2 * len(SCHEDULE["rotation"])] == mods[:len(SCHEDULE["rotation"])]    # it wraps, never runs out
    assert h.page.evaluate("NoyvjWeekly.forGame('grid', '2026-12-23').modifier") == "grid_level_coal_town"
    assert h.page.evaluate("NoyvjWeekly.forGame('drift', '2026-12-23')") is None


def test_a_bad_schedule_is_dropped_never_trusted(harness):
    h = open_page(harness)
    result = h.page.evaluate("""(good) => [
        NoyvjWeekly.sanitizeSchedule(null), NoyvjWeekly.sanitizeSchedule({version: 2}),
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {anchor: '2026-12-22'})),   // not a Monday
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {rotation: [{game: 'X Y', modifier: 'a', title: 't', rules: 'r', done_when: 'd'}]})),
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {rotation: [{game: 'a', modifier: 'a b', title: 't', rules: 'r', done_when: 'd'}]})),
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {rotation: [{game: 'a', modifier: 'ab', title: '', rules: 'r', done_when: 'd'}]})),
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {rotation: [good.rotation[0], {game: 1}, 'x', null]})).rotation.length,
        NoyvjWeekly.sanitizeSchedule(Object.assign({}, good, {rotation: [Object.assign({}, good.rotation[0], {minutes: 999, title: 'x'.repeat(500)})]})).rotation[0],
    ]""", FIXED)
    assert result[:6] == [None] * 6 and result[6] == 1
    assert result[7]["minutes"] == 90 and len(result[7]["title"]) == 90


def test_this_devices_record_is_idempotent_cleaned_and_capped(harness):
    h = open_page(harness)
    h.page.evaluate("(s) => { NoyvjWeekly.setSchedule(s); }", FIXED)
    out = h.page.evaluate("""() => {
        const w = NoyvjWeekly.forGame('alpha', '2026-12-23');
        const a = NoyvjWeekly.state(w);
        NoyvjWeekly.accept(w);
        const b = NoyvjWeekly.state(w);
        NoyvjWeekly.leave(w);
        const c = NoyvjWeekly.state(w);
        const first = NoyvjWeekly.markDone(w), second = NoyvjWeekly.markDone(w);
        return [a, b, c, first, second, NoyvjWeekly.state(w), NoyvjWeekly.state(null)];
    }""")
    assert out[0] == {"accepted": False, "done": False} and out[1] == {"accepted": True, "done": False} and out[2] == {"accepted": False, "done": False}
    assert out[3] is True and out[4] is False and out[5] == {"accepted": True, "done": True} and out[6] == {"accepted": False, "done": False}
    stored = json.loads(h.page.evaluate("localStorage.getItem('noyvj-weekly-v1')"))
    assert stored["version"] == 1 and list(stored["weeks"]) == ["2026-W52"] and stored["weeks"]["2026-W52"]["done"] is True
    h.page.evaluate("""() => localStorage.setItem('noyvj-weekly-v1', JSON.stringify({version: 1, weeks: {
        '2026-W52': {game: 'alpha', modifier: 'alpha_one', accepted: 'yes', done: 1},
        'bad': {game: 'alpha', modifier: 'alpha_one'}, '2026-W51': {game: 'Bad Game', modifier: 'x'}, '2026-W50': 5}}))""")
    assert h.page.evaluate("NoyvjWeekly.read()") == {"version": 1, "weeks": {"2026-W52": {
        "game": "alpha", "modifier": "alpha_one", "accepted": False, "done": False, "accepted_at": "", "done_at": ""}}}
    h.page.evaluate("() => localStorage.setItem('noyvj-weekly-v1', '{not json')")
    assert h.page.evaluate("Object.keys(NoyvjWeekly.read().weeks).length") == 0
    h.page.evaluate("""() => { localStorage.removeItem('noyvj-weekly-v1'); for (let i = 0; i < 40; i++) {
        const w = NoyvjWeekly.pick(NoyvjWeekly.currentSchedule(), NoyvjWeekly.addDays('2026-12-21', 7 * i)); NoyvjWeekly.accept(w); } }""")
    assert h.page.evaluate("Object.keys(NoyvjWeekly.read().weeks).length") == 30


def test_the_game_card_is_labelled_keyboard_reachable_calm_and_big_enough(harness):
    h = open_page(harness)
    h.page.evaluate("(s) => { NoyvjWeekly.setSchedule(s); }", FIXED)
    assert h.page.evaluate("NoyvjWeekly.mountBanner('beta')") is None          # not beta's week: no card at all
    assert h.page.evaluate("document.getElementById('noyvj-weekly-banner')") is None
    h.page.evaluate("NoyvjWeekly.mountBanner('alpha')")
    banner = h.page.locator("#noyvj-weekly-banner")
    assert banner.get_attribute("aria-label") == "Weekly challenge" and banner.evaluate("e => e.tagName") == "ASIDE"
    toggle = h.page.locator(".noyvj-weekly-toggle")
    assert toggle.get_attribute("aria-expanded") == "true" and "Alpha: one" in toggle.inner_text()
    text = banner.inner_text()
    assert "Rule one." in text and "Done when: Done one." in text and "About 30 minutes" in text and "Nothing is timed and nothing is lost" in text
    assert "Not taken on yet" in text
    for locator in (toggle, h.page.get_by_role("button", name="Take it on")):
        box = locator.bounding_box()
        assert box["height"] >= 44 and box["width"] >= 44
    h.page.keyboard.press("Tab")
    h.page.get_by_role("button", name="Take it on").focus()
    h.page.keyboard.press("Enter")
    assert "Taken on. Play as usual" in banner.inner_text() and h.page.get_by_role("button", name="Step back").is_visible()
    assert json.loads(h.page.evaluate("localStorage.getItem('noyvj-weekly-v1')"))["weeks"]["2026-W52"]["accepted"] is True
    h.page.evaluate("NoyvjWeekly.report('alpha', '2 of 5 done', false, 'a note')")
    assert "2 of 5 done" in banner.inner_text() and "a note" in banner.inner_text()
    h.page.keyboard.press("Escape")
    assert toggle.get_attribute("aria-expanded") == "false" and h.page.locator("#noyvj-weekly-panel").is_hidden()
    h.page.reload()
    assert not h.errors


def test_finishing_the_week_says_done_once_and_never_anything_unkind(harness):
    h = open_page(harness)
    h.page.evaluate("(s) => { NoyvjWeekly.setSchedule(s); NoyvjWeekly.mountBanner('alpha'); }", FIXED)
    h.page.evaluate("NoyvjWeekly.accept(NoyvjWeekly.forGame('alpha'))")
    assert h.page.evaluate("NoyvjWeekly.finish('alpha')") is True and h.page.evaluate("NoyvjWeekly.finish('alpha')") is False
    text = h.page.locator("#noyvj-weekly-banner").inner_text()
    assert "✓ Done" in text and "Well played" in text and not h.page.get_by_role("button", name="Take it on").is_visible()
    assert not any(word in text.lower() for word in ("missed", "failed", "streak", "behind"))
    assert json.loads(h.page.evaluate("NoyvjWeekly.statusJson('alpha')")) == {"week": "2026-W52", "modifier": "alpha_one", "title": "Alpha: one", "accepted": True, "done": True}
    assert h.page.evaluate("NoyvjWeekly.statusJson('beta')") == ""


def test_the_card_on_a_phone_has_no_sideways_scroll_and_follows_the_light_theme(harness):
    h = open_page(harness, size=(360, 740), touch=True)
    h.page.evaluate("(s) => { NoyvjWeekly.setSchedule(s); document.documentElement.dataset.theme = 'light'; NoyvjWeekly.mountBanner('alpha'); }", FIXED)
    assert h.page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    box = h.page.locator("#noyvj-weekly-banner").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 360 and box["y"] + box["height"] <= 740
    assert h.page.locator("#noyvj-weekly-banner").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(244, 247, 255)"
    assert h.page.locator("#noyvj-weekly-banner").evaluate("e => getComputedStyle(e).color") == "rgb(27, 35, 64)"
    assert h.page.locator(".noyvj-weekly-toggle").get_attribute("aria-expanded") == "false"      # a phone starts with the card folded


def test_the_card_starts_folded_on_the_desktop_layout_and_opens_on_request(harness):
    h = open_page(harness, size=(1366, 768))
    h.page.evaluate("(s) => { window.NOYVJ_LAYOUT = 'pc'; NoyvjWeekly.setSchedule(s); NoyvjWeekly.mountBanner('alpha'); }", FIXED)
    toggle = h.page.locator(".noyvj-weekly-toggle")
    assert toggle.get_attribute("aria-expanded") == "false" and "Alpha: one" in toggle.inner_text()
    toggle.click()
    assert toggle.get_attribute("aria-expanded") == "true" and h.page.locator("#noyvj-weekly-panel").is_visible()


# ---- the hub card -----------------------------------------------------------------------------
HUB_INIT = "for (const k of ['hub-onboarding-seen','hub_tour_seen','tutorial-seen:hub']) localStorage.setItem(k,'1');"


def open_hub(harness, query="?event-date=2026-12-23", **kw):
    h = harness(init_scripts=[HUB_INIT], **kw)
    h.goto("/index.html" + query)
    return h


def test_the_hub_shows_this_weeks_challenge_under_the_today_strip(harness):
    h = open_hub(harness)
    h.page.wait_for_selector("#weekly-card:not([hidden])", timeout=15000)
    card = h.page.locator("#weekly-card")
    assert card.evaluate("e => e.previousElementSibling.id") == "today-strip"
    text = card.inner_text()
    first = SCHEDULE["rotation"][0]
    assert first["title"] in text and first["rules"] in text and "Done when:" in text and "About 45 minutes" in text
    assert "Dec 21 to Dec 27 (UTC)" in text and "Not taken on yet" in text and "Next week: Drift, Standard tier, Thriving by round 16." in text
    link = card.locator("a.weekly-play")
    assert link.get_attribute("href") == "games/grid/index.html" and link.inner_text() == "Play Grid"
    assert link.bounding_box()["height"] >= 44
    assert card.locator("h2").get_attribute("id") == "weekly-heading" and card.get_attribute("aria-labelledby") == "weekly-heading"
    assert not any(word in text.lower() for word in ("missed", "failed", "streak", "behind"))
    assert h.page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert not [call for call in h.api_calls if "weekly" in call[1]]       # nothing about the weekly card leaves the device


def test_the_hub_card_reads_this_devices_record_and_the_week_changes_on_monday(harness):
    h = open_hub(harness)
    h.page.wait_for_selector("#weekly-card:not([hidden])", timeout=15000)
    h.page.evaluate("""() => { const w = NoyvjWeekly.forGame('grid', '2026-12-23'); NoyvjWeekly.accept(w); }""")
    h.page.wait_for_function("document.querySelector('#weekly-card').innerText.includes('Taken on. Open Grid')")
    h.page.evaluate("() => NoyvjWeekly.markDone(NoyvjWeekly.forGame('grid', '2026-12-23'))")
    h.page.wait_for_function("document.querySelector('#weekly-card').innerText.includes('Done this week on this device')")
    h2 = open_hub(harness, "?event-date=2026-12-28")
    h2.page.wait_for_selector("#weekly-card:not([hidden])", timeout=15000)
    assert SCHEDULE["rotation"][1]["title"] in h2.page.locator("#weekly-card").inner_text()
    assert "Not taken on yet" in h2.page.locator("#weekly-card").inner_text()          # a new week starts clean, with no word about the last


def test_the_hub_card_on_a_phone_in_the_light_theme(harness):
    h = open_hub(harness, size=(360, 740), touch=True)
    h.page.evaluate("document.documentElement.dataset.theme = 'light'")
    h.page.wait_for_selector("#weekly-card:not([hidden])", timeout=15000)
    assert h.page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert h.page.locator("#weekly-card").evaluate("e => getComputedStyle(e).backgroundColor") == "rgba(255, 255, 255, 0.85)"
    box = h.page.locator("#weekly-card").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 360


@pytest.mark.parametrize("fixed_date", ["2026-12-23", "2027-03-10"])
def test_the_hub_card_model_is_plain_data(harness, fixed_date):
    h = open_hub(harness, "?event-date=" + fixed_date)
    h.page.wait_for_selector("#weekly-card:not([hidden])", timeout=15000)
    model = h.page.evaluate("""(d) => { const w = NoyvjWeekly.current(d); return HubWeekly.cardModel(w, NoyvjWeekly.next(NoyvjWeekly.currentSchedule(), d), {accepted: false, done: false}, {}); }""", fixed_date)
    assert model["href"].startswith("games/") and model["href"].endswith("/index.html") and model["play"].startswith("Play ")
    assert model["heading"] == "This week’s challenge" and model["next"].startswith("Next week: ")
