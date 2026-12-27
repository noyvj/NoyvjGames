"""Where the keyboard focus goes around the confirm dialog and the Desktop windows.

Focus left on the button behind a dialog (or dropped on the page) makes Enter and Space act on the wrong thing and
stops the shortcuts of games that listen on their board.
"""

PAGE = """<!doctype html><html data-layout="pc"><head>
<link rel="stylesheet" href="/shared/pc-shell.css">
<script src="/shared/confirm-dialog.js"></script></head><body>
<div id="game">
  <div class="game-toolbar"><button id="ach-button" type="button">Achievements</button>
    <button id="news-button" type="button">News</button></div>
  <div id="board" tabindex="0">board</div>
  <div id="ach-panel" class="section" hidden>ach</div>
  <div id="news-panel" class="section" hidden>news</div>
</div>
<script>
  for (const n of ["ach", "news"]) document.getElementById(n + "-button").addEventListener("click", () => {
    const p = document.getElementById(n + "-panel"); p.hidden = !p.hidden; });
  window.NOYVJ_PC_WINDOWS = [{panel: "ach-panel", toggle: "ach-button", title: "Achievements"},
                             {panel: "news-panel", toggle: "news-button", title: "News"}];
  window.NOYVJ_PC_TOOLBAR = {icons: [["ach-button", "A"]], menu: [{heading: "More", ids: ["news-button"]}]};
  window.NOYVJ_PC_ZONES = {topbar: [".game-toolbar"], stage: ["#board"], side: [], hidden: []};
  window.keys = [];
  document.getElementById("board").addEventListener("keydown", e => window.keys.push(e.key));
  document.addEventListener("keydown", e => window.docKeys = (window.docKeys || []).concat(e.key));
</script>
<script src="/shared/pc-shell.js"></script></body></html>"""


def _open(harness):
    h = harness()
    h.pages["/t.html"] = PAGE
    h.goto()
    h.page.wait_for_selector("#pc-menu-button")
    return h


def _focused(page):
    return page.evaluate("document.activeElement.id || document.activeElement.className")


def test_confirm_dialog_takes_the_keys_and_gives_focus_back(harness):
    h = _open(harness)
    page = h.page
    page.focus("#board")
    page.evaluate("window.done = 0; ConfirmDialog.ask({id: 'x', message: 'Sure?', onConfirm: () => window.done++})")
    assert _focused(page) == "confirm-dialog-cancel"
    page.keyboard.press("Space")          # Cancel, not whatever was behind the dialog
    assert page.evaluate("[done, window.keys, window.docKeys || []]") == [0, [], []]
    assert _focused(page) == "board"
    page.keyboard.press("ArrowLeft")
    assert page.evaluate("window.keys") == ["ArrowLeft"]

    for close in ("Escape", "confirm"):
        page.evaluate("ConfirmDialog.ask({id: 'x', message: 'Sure?', onConfirm: () => window.done++})")
        if close == "Escape":
            page.keyboard.press("Escape")
        else:
            page.click("#confirm-dialog-confirm")
        assert _focused(page) == "board"
    assert page.evaluate("done") == 1


def test_window_opened_from_the_menu_keeps_focus_and_returns_it(harness):
    h = _open(harness)
    page = h.page
    page.focus("#board")
    page.keyboard.press("Escape")         # opens the Menu
    page.click("#news-button")
    page.wait_for_function("document.querySelector('#pc-menu-panel').hidden")
    assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Close News"
    page.keyboard.press("Escape")
    assert _focused(page) == "board"

    page.click("#pc-menu-button")
    page.click("#news-button")
    page.wait_for_function("document.querySelector('#pc-menu-panel').hidden")
    page.keyboard.press("Escape")
    assert _focused(page) == "pc-menu-button"
