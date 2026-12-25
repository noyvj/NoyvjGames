"""Shared setup for the pointer and touch view browser tests (the Desktop page and a phone-sized Classic page)."""

from browser_helpers import READY

SKIP_TUTORIAL = "() => { const o = document.getElementById('tutorial-overlay'); if (o) o.remove(); }"


def open_page(p, base, page_name="pc.html", width=1280, height=800, touch=False, storage=None):
    """Opens a page ready to play. `storage` is a dict of localStorage values set before the page's scripts run."""
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block",
                              has_touch=touch, is_mobile=touch)
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    if storage:
        ctx.add_init_script("(() => { if (sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded', '1'); "
                            "for (const [k, v] of Object.entries(%s)) localStorage.setItem(k, v); })()" % _json(storage))
    page = ctx.new_page()
    page.errors = []
    page.on("pageerror", lambda error: page.errors.append(str(error)))
    page.goto(base + page_name + "#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("() => !!window.ContinuumUI && document.querySelector('#speed-pause-button') !== null")
    page.wait_for_timeout(600)
    page.evaluate(SKIP_TUTORIAL)
    return browser, page


def _json(value):
    import json

    return json.dumps(value)


def fits(page):
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
