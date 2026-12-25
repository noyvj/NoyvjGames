"""R4-PD-4: Arkship mode is page code (arkship.js, terms.js, CSS): words and pictures only."""
import json
import shutil
import subprocess

import pytest

from pagefiles import GAME_DIR, game_css, page_text


def test_the_setting_is_wired_into_both_pages():
    for name in ("index.html", "pc.html"):
        html = (GAME_DIR / name).read_text(encoding="utf-8")
        assert 'id="arkship-toggle-button"' in html
        assert html.index('src="arkship.js"') < html.index('src="terms.js"')
    assert "html.arkship .region-visual" in game_css()


def test_it_never_touches_the_rules_or_the_save():
    source = (GAME_DIR / "arkship.js").read_text(encoding="utf-8")
    assert '"drift-setting"' in source
    assert "pyodide" not in source and "setInterval" not in source and "setTimeout" not in source


def test_the_real_world_notes_keep_their_earth_wording():
    html = page_text()
    for marker in ('class="context-blurb" data-real', 'class="context-toggle" data-real open',
                   'real-world-note" data-real', 'id="info-page-panel" class="section" data-real'):
        assert marker in html, marker


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_retelling_reads_naturally():
    cases = ["A region under displacement pressure", "Housing and Infrastructure", "regional hub", "Neighbouring district",
             "a regional plan for a region", "Town view", "regionally downtown"]
    script = (
        "global.window={localStorage:{getItem:()=>null}};global.document={readyState:'loading',addEventListener(){}};"
        f"require({json.dumps(str(GAME_DIR / 'arkship.js'))});"
        f"console.log(JSON.stringify({json.dumps(cases)}.map(window.DriftArk.translate)))"
    )
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [
        "An ark under evacuation pressure", "Habitat and Life Support", "shipwide hub", "Sister Ring",
        "a shipwide plan for an ark", "Ring view", "regionally downtown",
    ]
