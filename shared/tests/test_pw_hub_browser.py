"""TODO-NEXT section PW on the hub: the greeting and the other "made for you" pieces in #pw-hub."""

from pw_support import open_hub, overflow


def test_greeting_shows_and_can_be_turned_off(harness):
    h = open_hub(harness)
    text = h.page.inner_text("#pw-greeting-text")
    assert text and "streak" not in text.lower() and "days in a row" not in text.lower()
    late = h.page.evaluate("HubPW.greetingFor(new Date(2026, 0, 5, 2, 0))")
    assert late in ("Up late? Nothing here needs finishing tonight.", "Quiet hours. Everything keeps until you want it.",
                    "Hello, night owl. Take any pace you like, or none.")
    h.page.click("#pw-hub .pw-greeting button")
    assert h.page.query_selector("#pw-greeting-text") is None
    h.page.reload()
    h.page.wait_for_function("window.HubPW")
    assert h.page.query_selector("#pw-greeting-text") is None
    assert not h.errors


def test_the_strip_fits_a_phone(harness):
    h = open_hub(harness, size=(360, 740))
    assert overflow(h.page) <= 0


def test_low_energy_shelf_lists_calm_games_and_hides(harness):
    h = open_hub(harness)
    links = h.page.eval_on_selector_all("#pw-hub .pw-shelf a", "els => els.map(a => a.getAttribute('href'))")
    calm = h.page.evaluate("NoyvjCalm.CALM_GAMES")
    assert len(links) >= 10 and all(href.split('/')[1] in calm for href in links)
    h.page.click("#pw-hub .pw-shelf .pw-quiet")
    assert h.page.query_selector("#pw-hub .pw-shelf") is None
    h.page.reload()
    h.page.wait_for_selector("#pw-greeting-text")
    assert h.page.query_selector("#pw-hub .pw-shelf") is None
