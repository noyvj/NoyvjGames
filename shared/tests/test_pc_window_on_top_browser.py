"""A Desktop window must sit above the backdrop: a game stylesheet that makes #game its own layer (position plus
z-index) traps the windows underneath it, and then nothing in them can be clicked."""

import pytest

WORKSHOP_GAMES = ["apothecary-boil", "bench-calibrate"]


@pytest.mark.parametrize("slug", WORKSHOP_GAMES)
def test_desktop_window_is_above_the_backdrop(harness, slug):
    h = harness(size=(1280, 720))
    page = h.goto(f"/games/{slug}/pc.html#play")
    page.wait_for_selector(".pc-window-frame", state="attached")
    for panel in page.evaluate("window.NOYVJ_PC_WINDOWS.map(w => w.panel)"):
        page.evaluate("p => { document.getElementById(p).hidden = false; }", panel)
        page.wait_for_selector(f".pc-window-frame:has(#{panel}) .pc-window-close", state="visible")
        page.click(f".pc-window-frame:has(#{panel}) .pc-window-close", timeout=3000)
        page.wait_for_selector(f"#{panel}", state="hidden")
