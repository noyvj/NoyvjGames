"""Helpers for the tests of the "made for you" features (TODO-NEXT section PW)."""

QUIET = "localStorage.setItem('hub-onboarding-seen','1'); localStorage.setItem('tutorial-seen:hub','1')"


def open_hub(harness, init=(), size=(1280, 900), path="/index.html", wait="#pw-hub .pw-greeting"):
    h = harness(size=size, init_scripts=[QUIET] + list(init))
    h.goto(path)
    if wait:
        h.page.wait_for_selector(wait)
    return h


def overflow(page):
    """Pixels the page is wider than the window (0 means no sideways scrolling)."""
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
