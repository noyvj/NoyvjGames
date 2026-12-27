"""A demo game page with achievements, loaded the way a real game is (shared/info-footer.js starts the extras)."""

import json

from extras_support import open_demo, open_tools

ROWS = ('<button type="button" id="play-button">Play</button>'
        '<ul id="achievements-list">'
        '<li class="earned" data-achievement-id="first"><span class="tick">Earned</span><strong data-achievement-label>First Drop</strong><span>Water once.</span></li>'
        '<li data-achievement-id="ten"><span class="tick">3/10</span><strong data-achievement-label>Ten Trees</strong><span>Grow 10 trees.</span></li>'
        '<li data-achievement-id="far"><span class="tick">1/50</span><strong data-achievement-label>Fifty Trees</strong><span>Grow 50 trees.</span></li>'
        '<li data-achievement-id="hush"><span class="tick">Not yet</span><strong data-achievement-label>???</strong><span>A secret.</span></li>'
        '</ul>')
CATALOG = {"achievements": [
    {"id": "first", "label": "First Drop", "description": "Water once."},
    {"id": "ten", "label": "Ten Trees", "description": "Grow 10 trees."},
    {"id": "far", "label": "Fifty Trees", "description": "Grow 50 trees."},
    {"id": "hush", "label": "Quiet Grove", "description": "Plant at night."}]}
BODY = ROWS + '<script src="/shared/next-achievement-auto.js"></script>'


def open_game(chromium, body=BODY, slug="demo", size=(1280, 800), init_scripts=(), script="", responses=None):
    h = open_demo(chromium, body=body, slug=slug, size=size, init_scripts=init_scripts, script=script, responses=responses,
                  files={f"/games/{slug}/achievements.json": json.dumps(CATALOG)})
    h.page.wait_for_function("window.NoyvjPWGame")
    return h


__all__ = ["open_game", "open_tools", "BODY"]
