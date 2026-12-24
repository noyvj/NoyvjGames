"""Check the dream game renderer spike in headless Chromium (TODO DG-3).

Takes screenshots at phone width, fails on any page error or sideways scroll,
and prints draw cost with the CPU slowed to stand in for a phone.

    /usr/bin/python3 planning/dg-spike/check.py [screenshot-dir]
"""
import json
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE = (Path(__file__).parent / "index.html").resolve().as_uri()
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="dg-spike-"))
OUT.mkdir(parents=True, exist_ok=True)

SHOTS = {
    "1-first-night": "?stage=1&season=2",
    "2-workshop-spring": "?stage=2&season=0",
    "3-second-floor-winter": "?stage=3&season=3",
    "4-summer-east-cleared": "?stage=3&season=1&explored=1",
    "5-west-cleared": "?stage=3&season=2&explored=2",
}


def open_page(browser, query, width, height, dpr, errors):
    context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=dpr, has_touch=True)
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(PAGE + query)
    page.wait_for_timeout(500)
    return context, page


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, query in SHOTS.items():
            context, page = open_page(browser, query, 320, 640, 2, errors)
            if "explored=1" in query:
                page.evaluate("dgSpike.state.cam = 940; dgSpike.redraw()")
            if "explored=2" in query:
                page.evaluate("dgSpike.state.cam = 240; dgSpike.redraw()")
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / f"{name}.png"))
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            if overflow > 0:
                errors.append(f"{name}: page is {overflow}px wider than the screen")
            context.close()

        # Buttons: grow, season, explore clears fog, small buttons are 44px tall.
        context, page = open_page(browser, "?stage=1&season=2", 320, 640, 2, errors)
        page.click("#grow")
        page.click("#season")
        page.click("#explore")
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / "6-fog-clearing.png"))
        page.wait_for_timeout(1800)
        state = page.evaluate("[dgSpike.state.stage, dgSpike.state.season, dgSpike.state.explored, dgSpike.reveal()[0]]")
        if state != [2, 3, 1, 1]:
            errors.append(f"buttons: unexpected state {state}")
        small = page.evaluate("[...document.querySelectorAll('button')].filter(b => b.offsetHeight < 44).length")
        if small:
            errors.append(f"{small} buttons under 44px")
        context.close()

        context, page = open_page(browser, "?stage=3&season=2", 1100, 760, 1, errors)
        page.screenshot(path=str(OUT / "7-wide.png"))
        context.close()

        print("CPU slowdown | scene | results")
        for rate in (1, 4, 6):
            for town in (0, 40):
                context, page = open_page(browser, f"?stage=3&season=3&town={town}", 393, 660, 3, errors)
                page.context.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": rate})
                result = page.evaluate("dgSpike.measure()")
                print(f"{rate}x | {'town of 40 extra houses' if town else 'cabin and workshop'} | {json.dumps(result)}")
                context.close()
        browser.close()
    print("screenshots:", OUT)
    if errors:
        print("FAILED:", *errors, sep="\n  ")
        sys.exit(1)
    print("no page errors")


if __name__ == "__main__":
    main()
