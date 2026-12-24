"""AN-17: the difficulty choice changes only the help shown."""
import sys
import types

from .pagefiles import page_text


def _choose(level):
    sys.modules["js"].window = types.SimpleNamespace(NoyvjDifficulty=types.SimpleNamespace(get=lambda slug: level))


def test_only_easy_shows_the_preview(game_env):
    line = game_env.elements["easy-preview"]
    for level, shown in (("normal", False), ("easy", True), ("hard", False), ("easy", True)):
        _choose(level)
        game_env.module.render()
        assert ("Next round preview" in line.innerText) is shown


def test_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="easy-preview"' in html
