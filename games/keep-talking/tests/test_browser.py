"""The real page: every module kind opened through its own widgets, two browsers on one invite link, keyboard play and a 320px screen."""

import pytest

import jobs
from browser_helpers import READY, open_game

sync_api = pytest.importorskip("playwright.sync_api")
READY_JOB = "document.querySelector('#job-title').textContent !== 'The bench'"


def _enter(page, kind, answer):
    entry = page.locator("#entry")
    if kind == "lines":
        entry.locator('[data-value="%s"]' % answer).click()
        return
    if kind in ("dials", "lamps"):
        for i, n in enumerate(answer.split(",") if kind == "dials" else answer):
            page.select_option("#answer-slot-%d" % i, n)
    else:
        for value in (answer.split(",") if kind == "keys" else answer):
            entry.locator('[data-value="%s"]' % value).click()
    page.click('[data-testid="keep-talking-enter"]')


def _no_overflow(page):
    wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert wide <= 0, "page is %dpx too wide" % wide


def test_a_whole_job_of_every_kind_can_be_opened_from_both_solo_seats(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function(READY_JOB)
        page.click('[data-job="c1j1"]')
        page.click(".chapter-tab >> nth=5")
        for seat in ("solo-panel", "solo-manual"):
            page.click('[data-seat="%s"]' % seat)
            for i, module in enumerate(jobs.modules("c6j1")):
                page.click('[data-module="%d"]' % i)
                half = page.inner_text("#half")
                assert half and "{" not in half
                assert page.locator("#half svg.art").count() == (1 if seat == "solo-panel" else 0)
                for q in page.locator("#pim-questions button").all():
                    page.locator('#pim-questions [data-q="%s"]' % q.get_attribute("data-q")).click()
                assert "{" not in page.inner_text("#pim-log") and "Pim:" in page.inner_text("#pim-log")
                _enter(page, module["kind"], module["answer"])
                assert page.locator("#opened-card").is_visible(), (seat, module["kind"], page.inner_text("#answer-status"))
        assert "1/36" in page.inner_text("#stat-jobs")
        for _ in range(3):
            page.click('[data-testid="keep-talking-hint"]')
        assert page.locator("#hint-answer li").count() >= 1
        assert page.page_errors == [], page.page_errors
        browser.close()


def test_two_browsers_join_one_job_by_invite_link(base):
    with sync_api.sync_playwright() as p:
        browser, host = open_game(p, base)
        host.wait_for_function(READY_JOB)
        host.click('[data-seat="pair-panel"]')
        link = host.input_value("#invite-link")
        assert link.endswith("?join=C1J1&role=manual#play")
        other = browser.new_context(service_workers="block")
        other.route("**/*fastapicloud*/**", lambda route: route.abort())
        guest = other.new_page()
        errors = []
        guest.on("pageerror", lambda e: errors.append(str(e)))
        guest.goto(link)
        guest.wait_for_function(READY, timeout=90000)
        guest.wait_for_function(READY_JOB)
        assert "join=" not in guest.url
        assert guest.locator('[data-seat="pair-manual"][aria-pressed="true"]').count() == 1
        assert guest.locator("#half .manual-page").count() > 0 and guest.locator("#half svg.art").count() == 0
        assert host.locator("#half svg.art").count() == 1 and not guest.locator("#pim-box").is_visible()
        for i, module in enumerate(jobs.modules("c1j1")):
            for page in (host, guest):
                page.click('[data-module="%d"]' % i)
                _enter(page, module["kind"], module["answer"])
        for page in (host, guest):
            assert page.inner_text("#stat-friend") == "1"
        guest.goto(base + "index.html?join=%3Cimg%3E&role=boss#play")
        guest.wait_for_function(READY, timeout=90000)
        guest.wait_for_function("document.querySelector('#answer-status').textContent.includes('not one this game can read')")
        assert errors == [] and host.page_errors == [], (errors, host.page_errors)
        browser.close()


def test_a_320px_screen_and_the_keyboard(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=640)
        page.wait_for_function(READY_JOB)
        page.click("#wall-toggle-button")
        for job_id, seat in (("c6j1", "solo-panel"), ("c6j1", "pair-manual"), ("c5j1", "solo-panel")):
            page.click('[data-key="locker%s"]' % job_id)
            page.click('[data-seat="%s"]' % seat)
            for i in range(len(jobs.kinds_of(job_id))):
                page.click('[data-module="%d"]' % i)
                _no_overflow(page)
        page.click('[data-seat="solo-panel"]')
        page.click(".chapter-tab >> nth=4")
        module = jobs.modules("c5j1")[0]
        assert module["kind"] == "cross"
        page.click('[data-module="0"]')
        page.locator('#entry [data-value="U"]').focus()
        arrows = {"U": "ArrowUp", "D": "ArrowDown", "L": "ArrowLeft", "R": "ArrowRight"}
        for letter in module["answer"]:
            page.keyboard.press(arrows[letter])
        page.locator('[data-testid="keep-talking-enter"]').focus()
        page.keyboard.press("Enter")
        assert page.locator("#opened-card").is_visible(), page.inner_text("#answer-status")
        page.keyboard.press("]")
        assert "c5j2" == page.evaluate("window.KeepTalkingApp.view.job.id")
        assert page.page_errors == [], page.page_errors
        browser.close()


@pytest.mark.parametrize("width,height", [(1366, 768), (1920, 1080)])
def test_the_desktop_boot_plays_and_fits(base, width, height):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "pc.html?join=C2J1&role=panel#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function(READY_JOB)
        assert page.evaluate("window.KeepTalkingApp.view.job.id") == "c2j1"
        module = jobs.modules("c2j1")[0]
        _enter(page, module["kind"], module["answer"])
        assert page.locator("#opened-card").is_visible()
        page.click('.pc-icon-button[aria-label^="Vault Wall"]')
        assert page.locator("#wall-holder .locker").first.is_visible()
        _no_overflow(page)
        page.keyboard.press("Escape")
        page.click('[data-seat="pair-manual"]')
        assert page.input_value("#invite-link").endswith("/index.html?join=C2J1&role=panel#play")
        assert errors == [], errors
        browser.close()
