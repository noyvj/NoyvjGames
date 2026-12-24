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
