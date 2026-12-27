"""Desktop on a short window: the stage and the side column scroll rather than being cut off by a page that cannot."""

PAGE = """<!doctype html><html data-layout="pc"><head><link rel="stylesheet" href="/shared/pc-shell.css"></head><body>
<div id="game">
  <div id="top">title</div>
  <div id="view"><div style="height:900px">tall</div><button id="low-stage" type="button">low</button></div>
  <div id="panel"><div style="height:900px">tall</div><button id="low-side" type="button">low</button></div>
</div>
<script>window.NOYVJ_PC_ZONES = {topbar: ["#top"], stage: ["#view"], side: ["#panel"], hidden: []};</script>
<script src="/shared/pc-shell.js"></script></body></html>"""


def test_stage_and_side_scroll_to_their_last_control(harness):
    h = harness(size=(1280, 720))
    h.pages["/t.html"] = PAGE
    page = h.goto()
    for column, button in (("#pc-stage", "low-stage"), ("#pc-side", "low-side")):
        page.hover(column)
        page.mouse.wheel(0, 3000)
        page.wait_for_timeout(300)
        assert page.evaluate("""id => { const b = document.getElementById(id), r = b.getBoundingClientRect();
            return document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b; }""", button), column
