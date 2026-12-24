"""Set-up for the phone-width browser tests: a touch phone page, and finger gestures sent through the browser itself."""
from browser_helpers import open_game  # noqa: F401


def open_phone(p, base, width=360, height=740):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", has_touch=True)
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(
        "!!window.pyodide && !!window.pyodide.globals.get('get_state')"
        " && document.getElementById('clear-button').textContent !== 'Loading...'", timeout=90000)
    page.wait_for_timeout(500)
    return browser, page


def touch(page, frames, pause=40):
    """frames is a list of finger positions, one list of (x, y) per moment: the first touches down, the last lifts."""
    cdp = page.context.new_cdp_session(page)

    def points(frame):
        return [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(frame)]

    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": points(frames[0])})
    for frame in frames[1:]:
        page.wait_for_timeout(pause)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": points(frame)})
    page.wait_for_timeout(pause)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()
    page.wait_for_timeout(200)


__all__ = ["open_game", "open_phone", "touch"]
