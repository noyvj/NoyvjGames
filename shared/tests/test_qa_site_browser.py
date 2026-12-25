"""Quality pass 2026-12-25 (site): Escape on the shared confirm dialog, the floating pills above a docked
phone bar, and the Desktop top bar in a very narrow window."""

from conftest import page_html


def script(name):
    return f'<script src="/shared/{name}"></script>'


def test_escape_is_cancel_and_goes_no_further(harness):
    h = harness()
    h.pages["/t.html"] = page_html(script("confirm-dialog.js"), """<script>
      window.confirmed = 0; window.behind = 0;
      document.addEventListener("keydown", (e) => { if (e.key === "Escape") window.behind++; });
      window.ask = () => ConfirmDialog.ask({ id: "t", message: "Sure?", onConfirm: () => window.confirmed++ });
    </script>""")
    p = h.goto()
    p.evaluate("ask()")
    p.check("#confirm-dialog-skip-checkbox")
    p.keyboard.press("Escape")
    assert not p.is_visible("#confirm-dialog-overlay")
    assert p.evaluate("[confirmed, behind]") == [0, 0]
    assert p.evaluate("localStorage.getItem('confirm-dialog:skip:t')") is None      # cancelling remembers nothing
    p.keyboard.press("Escape")                                                      # closed: the game gets the key
    assert p.evaluate("behind") == 1
    p.evaluate("ask()")
    p.click("#confirm-dialog-confirm")
    assert p.evaluate("confirmed") == 1


DOCK_PAGE = page_html(
    '<link rel="stylesheet" href="/shared/theme-light-games.css">'
    '<style>@media (max-width:640px){#dock.mobile-docked{position:fixed;left:0;right:0;bottom:0;height:300px}}'
    'button{min-height:44px}</style>'
    '<script src="/shared/theme.js" data-floating-toggle></script>' + script("mobile-dock.js"),
    '<div id="game"><div id="dock"><button id="turn">End turn</button></div></div>'
    '<script src="/shared/story-toggle.js" data-game-id="t" data-story-selectors=".story"></script>'
    '<script>MobileDock.init("#dock");</script>')


def boxes(page):
    return page.evaluate("""() => Object.fromEntries(['dock', 'theme-toggle-floating', 'story-toggle'].map((id) => {
      const r = document.getElementById(id).getBoundingClientRect(); return [id, { t: r.top, b: r.bottom }]; }))""")


def test_floating_pills_sit_above_a_docked_bar_and_return_when_it_goes(harness):
    h = harness(size=(360, 740))
    h.pages["/t.html"] = DOCK_PAGE
    p = h.goto()
    p.wait_for_function("document.documentElement.style.getPropertyValue('--mobile-dock-clearance') === '300px'")
    b = boxes(p)
    assert b["story-toggle"]["b"] <= b["dock"]["t"]
    assert b["theme-toggle-floating"]["b"] <= b["story-toggle"]["t"]
    p.evaluate("document.getElementById('dock').style.height = '120px'")             # the sheet shrinks
    p.wait_for_function("document.documentElement.style.getPropertyValue('--mobile-dock-clearance') === '120px'")
    p.set_viewport_size({"width": 1000, "height": 740})                             # undocked
    p.wait_for_function("document.documentElement.style.getPropertyValue('--mobile-dock-clearance') === '0px'")
    assert 740 - boxes(p)["story-toggle"]["b"] < 90


def test_desktop_top_bar_does_not_stack_its_icons_over_the_title_at_360px(harness):
    h = harness(size=(360, 740))
    # the rule most games' pc.css uses, which left the toolbar column too narrow for one button
    h.pages["/t.html"] = page_html(
        '<link rel="stylesheet" href="/shared/pc-shell.css"><style>'
        '#pc-topbar { grid-template-columns: auto minmax(0, 1fr); grid-template-areas: "title tools"; padding-right: 7.5rem; }'
        'h1 { font-size: 24px; width: 200px }</style>',
        '<div id="game"><div id="pc-topbar"><a class="hub-back-link" href="#">All games</a><h1>Aftermath</h1>'
        '<div class="game-toolbar" style="display:flex">' + '<button class="pc-icon-button">x</button>' * 4 +
        '</div></div></div>', extra_attrs='data-layout="pc"')
    p = h.goto()
    title = p.locator("h1").bounding_box()
    buttons = [p.locator(".pc-icon-button").nth(i).bounding_box() for i in range(4)]
    assert len({round(b["y"]) for b in buttons}) == 1
    assert buttons[0]["y"] >= title["y"] + title["height"]


def test_opening_a_game_offline_does_not_report_the_service_worker_as_an_error(harness):
    h = harness()
    h.pages["/t.html"] = page_html(script("error-boundary.js"), "<p>x</p>")
    p = h.goto()
    offline = "Failed to register a ServiceWorker for scope ('x') with script ('sw.js'): An unknown error occurred when fetching the script."
    assert p.evaluate("(m) => NoyvjErrors.report(new TypeError(m))", offline) is False
    p.evaluate("(m) => { Promise.reject(new TypeError(m)); }", offline)
    p.wait_for_timeout(100)
    assert p.evaluate("NoyvjErrors.list().length") == 0
