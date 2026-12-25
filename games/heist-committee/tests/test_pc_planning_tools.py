"""R4-HCPC-1, -5, -8, -10: the Desktop page's planning and playback tools.

Engine facts are checked without a browser; the live checks drive pc.html (skipped without Playwright or the CDN).
Nothing reaches the live backend."""

import json

import pytest

import plancheck
from browser_helpers import open_game

CREW = ("dot", "pip", "bea", "tomasz", "hank")


def _noisy_action(C):
    return next(a for a in C.actions.values() if a.get("noise", 0) >= 1 and a["kind"] == "task")


def test_chain_notes_name_only_known_trouble():
    import content
    C = content.load()
    action = _noisy_action(C)
    noise_trouble = [c["id"] for c in C.complications.values() if "noise" in c.get("requires", [])]
    assert noise_trouble
    lo = C.complications[noise_trouble[0]]["beats"][0]
    lines = plancheck.chain_notes(C, action, lo - 1, 1, noise_trouble)
    assert lines and "could set off" in lines[0]
    assert plancheck.chain_notes(C, action, lo - 1, 1, []) == []


def _to_plan(page, placements=()):
    """Gets the live page to the planning screen for the pigeon museum."""
    page.evaluate("localStorage.clear()")
    page.evaluate("HC.send({action: 'new_career', seed: 11})")
    page.evaluate("HC.send({action: 'take_job', target: HC.view.board[0].id})")
    page.evaluate("HC.send({action: 'to_recruit'})")
    for cid in page.evaluate("HC.view.offer.map(c => c.id)")[:5]:
        page.evaluate("id => HC.send({action: 'hire', crew: id})", cid)
    page.evaluate("HC.send({action: 'confirm_crew'})")
    for lane, beat, cell in placements:
        page.evaluate("a => HC.send({action: 'place', lane: a[0], beat: a[1], cell: a[2]})", [lane, beat, cell])
    assert page.evaluate("HC.view.phase") == "plan"


def _open_pc(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function("window.HC && window.HC.view", timeout=90000)
    return browser, page


def test_hover_and_focus_show_the_cell_card(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _open_pc(p, base)
        _to_plan(page, [(0, 0, "sweet_talk")])
        cell = page.locator("[data-testid=heist-cell-0-0]")
        cell.hover()
        card = page.locator("#pc-cell-card")
        assert card.is_visible()
        text = card.inner_text()
        assert "Sweet-talk" in text and "Odds:" in text and "Could set off" in text.replace("COULD SET OFF", "Could set off")
        page.keyboard.press("Escape")
        assert card.is_hidden()
        page.locator("[data-testid=heist-cell-1-0]").focus()
        assert card.is_visible() and "Nothing planned here." in card.inner_text()
        box = card.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 1280 and box["y"] + box["height"] <= 800
        assert not page.page_errors, page.page_errors
        browser.close()


def test_film_strip_steps_back_and_forward_with_keys_and_playhead(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _open_pc(p, base)
        _to_plan(page, [(0, 0, "sweet_talk"), (1, 1, "lockpick")])
        page.evaluate("HC.send({action: 'start_heist'})")
        assert page.is_visible("#pc-filmstrip")
        for _ in range(3):
            page.keyboard.press("l")
        assert page.evaluate("HC.view.playback.cursor") == 3
        page.keyboard.press("j")
        assert page.evaluate("HC.playback.shown()") == 2 and page.evaluate("HC.view.playback.cursor") == 3
        assert "Looking back" in page.inner_text("#pb-status")
        assert page.locator("#pb-log li.beat-line").count() == 2
        page.locator("#pc-playhead").fill("1")
        assert page.locator("#pb-log li.beat-line").count() == 1
        page.click(".pc-frame[data-beat='3']")
        assert page.evaluate("HC.playback.shown()") == 3
        assert page.locator(".pc-frame:disabled").count() == page.evaluate("HC.view.playback.n") - 3
        page.keyboard.press("s")
        assert "2" in page.inner_text("#pc-strip-speed")
        page.keyboard.press("k")
        assert page.evaluate("HC.playback.playing()")
        page.keyboard.press("k")
        assert not page.evaluate("HC.playback.playing()")
        assert page.locator(".pc-chain li").count() >= 1
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        assert not page.page_errors, page.page_errors
        browser.close()


def test_client_brief_pops_out_and_follows_the_job(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _open_pc(p, base)
        button = page.locator("#client-brief-button")
        assert button.is_hidden()   # no job yet
        _to_plan(page)
        with page.expect_popup() as opened:
            button.click()
        pop = opened.value
        pop.wait_for_selector("h3")
        text = pop.inner_text("body")
        assert "Little Pigeon Museum" in text and "Get past the front desk" in text and "Complications" in text
        known = page.evaluate("HC.view.scout.complications.map(c => c.name)")
        assert all(name in text for name in known)
        page.evaluate("HC.send({action: 'abandon'})")
        if page.evaluate("HC.view.phase") == "board":
            assert "No job is open" in pop.inner_text("body")
        pop.close()

        # a browser that blocks pop-ups gets the same brief on the page
        _to_plan(page)
        page.evaluate("window.open = () => null")
        button.click()
        panel = page.locator("#pc-brief-panel")
        assert panel.is_visible() and "Get past the front desk" in panel.inner_text()
        page.keyboard.press("Escape")
        assert panel.is_hidden()
        assert not page.page_errors, page.page_errors
        browser.close()


def test_ties_hide_unseen_quirks_and_name_rivals():
    import content
    C = content.load()
    rivals = next((a, C.crew[a]["rival_of"][0]) for a in C.crew if C.crew[a].get("rival_of"))
    found = plancheck.ties(C, rivals, {}, set())
    assert any(t["kind"] == "clash" for t in found)
    key = "|".join(sorted(rivals))
    assert any("are friends" in t["text"] for t in plancheck.ties(C, rivals, {key: "friends"}, set()))
    everyone = list(C.crew)
    hidden = plancheck.ties(C, everyone, {}, set())
    seen = plancheck.ties(C, everyone, {}, set(everyone))
    assert len(seen) >= len(hidden) and all(t in seen for t in hidden)


def test_pointing_at_a_portrait_shows_pairs(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _open_pc(p, base)
        _to_plan(page)
        box = page.locator("#pc-ties-plan")
        assert "Point at a crew portrait" in box.inner_text()
        tie = page.evaluate("HC.view.ties.find(t => HC.view.crew_ids.includes(t.a) && HC.view.crew_ids.includes(t.b)) || null")
        lane = page.evaluate("t => t ? HC.view.crew_ids.indexOf(t.a) : 0", tie)
        page.locator("#timeline .lane-head").nth(lane).hover()
        assert "pairs" in box.inner_text().lower()
        if tie:
            assert tie["text"] in box.inner_text()
        page.locator("#timeline .lane-head .glyph").nth(1).focus()
        short = page.evaluate("HC.view.crew[1].short")
        assert short.lower() in box.locator("h3").inner_text().lower()
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        assert not page.page_errors, page.page_errors
        browser.close()
