"""The page's copy of the replay schema (replay-panel.js) must equal the engine's (dr_replay.SCHEMA): the action order is part of the
replay code format, so a drift would make codes unreadable. Also: the scripts load in order on both pages."""
import json
import re
from pathlib import Path

import dr_replay

GAME_DIR = Path(__file__).resolve().parent.parent


def test_page_schema_equals_the_engine_schema():
    literal = re.search(r"var SCHEMA = (\{.*?\});", (GAME_DIR / "replay-panel.js").read_text(encoding="utf-8")).group(1)
    assert json.loads(literal) == dr_replay.SCHEMA


def test_the_replay_scripts_load_in_order_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert html.index("shared/replay.js") < html.index("replay-panel.js") < html.index('src="app.js"'), page
        assert 'id="replay-panel"' in html and 'id="replay-toggle-button"' in html


def test_the_engine_modules_the_page_fetches_include_the_replay_ones():
    app = (GAME_DIR / "app.js").read_text(encoding="utf-8")
    assert '"dr_replay.py"' in app and '"../../shared/replay.py"' in app
    assert "DeadReckoningReplay.note(" in app and "DeadReckoningReplay.attach(" in app


def test_the_desktop_boot_registers_the_replay_window_and_menu_entry():
    cfg = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    assert ["replay-panel", "replay-toggle-button", "Replay"] in cfg["windows"]
    assert any("replay-toggle-button" in m["ids"] for m in cfg["toolbar"]["menu"])
