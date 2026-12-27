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


HINT = """<!doctype html><html data-layout="pc"><head><link rel="stylesheet" href="/shared/pc-shell.css"></head><body>
<div id="game">
  <div id="top">title</div><div id="view">view</div>
  <div id="panel" style="height:300px"><div style="height:250px">above</div>
    <div id="hint-box"><button id="hint-button" type="button">Would you like a suggestion?</button>
      <p id="hint-list"></p></div></div>
</div>
<script>
  document.getElementById("hint-button").addEventListener("click", () => {
    document.getElementById("hint-list").innerHTML = "<span style='display:block;height:100px'>a suggestion</span>"; });
  window.NOYVJ_PC_ZONES = {topbar: ["#top"], stage: ["#view"], side: ["#panel"], hidden: []};
</script>
<script src="/shared/pc-shell.js"></script></body></html>"""


def test_a_suggestion_below_the_fold_is_scrolled_into_view(harness):
    h = harness(size=(1280, 720))
    h.pages["/t.html"] = HINT.replace("<body>", "<body><style>#pc-side #panel{overflow:visible;height:auto}"
                                      "#pc-side{height:300px}</style>")
    page = h.goto()
    page.click("#hint-button")
    page.wait_for_function("""() => document.getElementById('hint-list').getBoundingClientRect().bottom
        <= document.getElementById('pc-side').getBoundingClientRect().bottom + 1""", timeout=3000)
