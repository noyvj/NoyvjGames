"""The page's copy of the replay schema (app-4-replay.js) must equal the engine's (signal_replay.SCHEMA): the action order is
part of the replay code format, so a drift would make codes unreadable."""
import json
import re

from .pagefiles import app_text


def test_page_schema_equals_the_engine_schema(game):
    import signal_replay

    literal = re.search(r"var SCHEMA = (\{.*?\});", app_text()).group(1)
    assert json.loads(literal) == signal_replay.SCHEMA


def test_the_replay_scripts_load_in_order_on_both_pages():
    from .pagefiles import GAME_DIR

    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert html.index("shared/replay.js") < html.index("app-4-replay.js") < html.index('src="app.js"'), page
