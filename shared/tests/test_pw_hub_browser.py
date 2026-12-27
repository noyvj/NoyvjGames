"""TODO-NEXT section PW on the hub: the greeting and the other "made for you" pieces in #pw-hub."""

from pw_support import open_hub, overflow


def open_more(harness, *args, **kwargs):
    h = open_hub(harness, *args, **kwargs)
    h.page.click("#pw-fold > summary")
    return h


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
    h = open_more(harness)
    links = h.page.eval_on_selector_all("#pw-more .pw-shelf a", "els => els.map(a => a.getAttribute('href'))")
    calm = h.page.evaluate("NoyvjCalm.CALM_GAMES")
    assert len(links) >= 10 and all(href.split('/')[1] in calm for href in links)
    h.page.click("#pw-more .pw-shelf .pw-quiet")
    assert h.page.query_selector("#pw-more .pw-shelf") is None
    h.page.reload()
    h.page.wait_for_selector("#pw-greeting-text")
    assert h.page.query_selector("#pw-more .pw-shelf") is None


def test_long_night_route_has_three_different_stops_and_no_timer(harness):
    h = open_more(harness, init=["localStorage.setItem('last-played:canopy', String(Date.now()))"])
    h.page.click("#pw-more [data-pick=route]")
    stops = h.page.eval_on_selector_all(".pw-route li", "els => els.map(e => e.textContent)")
    assert [s.split(":")[0] for s in stops] == ["Calm", "Thinking", "Building"]
    first = h.page.eval_on_selector_all(".pw-route a", "els => els.map(a => a.getAttribute('href'))")
    assert len(set(first)) == 3
    assert "games/canopy/index.html" != first[0]          # already played, so it is not the first calm stop
    h.page.click(".pw-answer button")
    assert h.page.eval_on_selector_all(".pw-route a", "els => els.map(a => a.getAttribute('href'))") != first
    h.page.click("#pw-more [data-pick=route]")
    assert h.page.query_selector(".pw-route") is None
    assert overflow(h.page) <= 0 and not h.errors


def test_suggestion_only_appears_when_asked(harness):
    h = open_more(harness)
    assert h.page.query_selector(".pw-suggestion") is None
    h.page.click("#pw-more [data-pick=suggest]")
    first = h.page.inner_text(".pw-suggestion")
    assert first.startswith("How about ")
    h.page.click(".pw-answer button")
    assert h.page.inner_text(".pw-suggestion") != first


def test_comfort_ticks_on_a_first_visit_apply_everywhere(harness):
    h = open_hub(harness)
    for name in ("bigText", "motion", "contrast", "words"):
        h.page.check(f".pw-comfort [data-comfort={name}]")
    html = "document.documentElement.getAttribute('%s')"
    assert h.page.evaluate(html % "data-big-text") == "true" and h.page.evaluate(html % "data-contrast") == "high"
    assert h.page.evaluate(html % "data-hub-reduced-motion") == "true"
    assert h.page.evaluate("localStorage.getItem('noyvj-extras:plain')") == "true"
    assert overflow(h.page) <= 0
    h.page.click(".pw-comfort-done")
    h.goto("/settings.html")                                   # another page keeps them
    h.page.wait_for_function("document.documentElement.getAttribute('data-big-text') === 'true'")
    assert h.page.is_checked("#settings-bigtext")
    h.goto("/index.html")
    h.page.wait_for_selector("#pw-greeting-text")
    assert h.page.query_selector(".pw-comfort") is None and not h.errors


def test_a_how_i_play_preset_flips_settings_and_can_be_put_back(harness):
    h = open_more(harness, init=["sessionStorage.getItem('seeded') || (localStorage.setItem('next-up-chip','on'), sessionStorage.setItem('seeded','1'))"])
    h.page.click("#pw-more [data-pick=preset]")
    h.page.click("[data-preset=calm]")
    get = h.page.evaluate
    assert get("localStorage.getItem('next-up-chip')") == "off"
    assert get("localStorage.getItem('noyvj-hints-pref:sol')") == "on"
    assert get("document.documentElement.getAttribute('data-hub-reduced-motion')") == "true"
    h.page.click("[data-preset=speed]")
    assert get("localStorage.getItem('noyvj-hints-pref:sol')") == "off" and get("localStorage.getItem('lite-mode')") == "true"
    h.page.click("[data-preset=undo]")
    assert get("localStorage.getItem('next-up-chip')") == "on"
    assert get("localStorage.getItem('noyvj-hints-pref:sol')") is None
    assert get("document.documentElement.getAttribute('data-hub-reduced-motion')") is None
    assert overflow(h.page) <= 0 and not h.errors


def test_a_returning_player_is_not_shown_the_first_visit_card(harness):
    h = open_hub(harness, init=["localStorage.setItem('last-played:canopy', '1')"])
    assert h.page.query_selector(".pw-comfort") is None
