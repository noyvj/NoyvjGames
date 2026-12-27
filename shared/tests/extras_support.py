"""A small game-like page for the tests of the site-wide extras (shared/site-extras.js and the files it loads): the
toolbar, settings and how-to panels every game has, loaded from a /games/<slug>/ path so shared/info-footer.js starts
the extras exactly as it does in a real game."""

from conftest import Harness

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="/shared/theme.js"></script>
<script src="/shared/info-footer.js" data-game-id="%(slug)s"></script>
<style>body { font-family: sans-serif; background: #101226; color: #eaeaf0; } [hidden] { display: none !important; }
.game-toolbar { display: flex; flex-wrap: wrap; gap: 0.4rem; }</style></head>
<body><main id="game"><h1>Demo</h1>
<div class="game-toolbar">
<button type="button" id="tutorial-restart-button">Tutorial</button>
<button type="button" id="achievements-toggle-button">Achievements</button>
<button type="button" id="howto-toggle-button">How to play</button>
<button type="button" id="settings-toggle-button">Settings</button>
</div>
<section id="settings-panel" hidden><h2>Settings</h2></section>
<section id="howto-panel" hidden></section>
%(body)s
</main>
<script>
document.getElementById("howto-toggle-button").addEventListener("click", () => {
  const panel = document.getElementById("howto-panel");
  if (!panel.innerHTML) panel.innerHTML = "<h2>How to play</h2><p>Water the seedlings to grow biodiversity.</p>";
  panel.hidden = !panel.hidden;
});
document.getElementById("settings-toggle-button").addEventListener("click", () => {
  const panel = document.getElementById("settings-panel"); panel.hidden = !panel.hidden;
});
%(script)s
</script></body></html>"""


def open_demo(chromium, body="", script="", slug="demo", size=(1280, 800), init_scripts=(), files=None, responses=None):
    harness = Harness(chromium, size=size, init_scripts=init_scripts)
    path = f"/games/{slug}/index.html"
    harness.pages[path] = PAGE % {"slug": slug, "body": body, "script": script}
    harness.pages.update(files or {})          # other pages or data files the demo game serves
    harness.api_responses.update(responses or {})
    harness.goto(path)
    harness.page.wait_for_selector("#noyvj-tools-button")
    harness.page.wait_for_load_state("load")
    harness.page.wait_for_timeout(150)
    return harness


def open_tools(harness):
    harness.page.click("#noyvj-tools-button")
    harness.page.wait_for_selector("dialog.noyvj-dialog[open]")
