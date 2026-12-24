"""scripts/new_game.py: a new game starts with the lazy chapter-pack pattern (TODO LZ-5) and its own tests pass."""

import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _script(tmp_path):
    spec = importlib.util.spec_from_file_location("new_game_under_test", ROOT / "scripts" / "new_game.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = tmp_path
    (tmp_path / "planning").mkdir()
    (tmp_path / "planning" / "toy-plan.md").write_text(
        "# Toy\n\n## Pitch\nA toy.\n\n## Milestones\n| # | Milestone | Content |\n|---|---|---|\n| 1 | Engine | rules |\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "wire-shared-includes.py", tmp_path / "scripts")
    return module


def test_a_new_page_starts_with_the_lazy_pack_pattern_and_passes_its_own_tests(tmp_path, capsys):
    module = _script(tmp_path)
    assert module.main(["toy", "Toy Game", "--page"]) == 0
    out = capsys.readouterr().out
    game = tmp_path / "games" / "toy"
    assert json.loads((game / "modules.json").read_text(encoding="utf-8")) == {"version": 1, "game": "toy", "packs": []}
    page = (game / "index.html").read_text(encoding="utf-8")
    assert page.index('shared/lazy-packs.js" data-game-id="toy" data-manifest="modules.json"') < page.index('src="app.js"')
    app = (game / "app.js").read_text(encoding="utf-8")
    assert "NoyvjPacks.requires" in app and "engine.needs" in app and "Promise.all" in app
    assert "def needs(" in (game / "game.py").read_text(encoding="utf-8")
    assert "5 passed" in out and "failed" not in out, out


def test_the_template_describes_the_pattern():
    text = (ROOT / "planning" / "game-template.md").read_text(encoding="utf-8")
    assert "Chapter content loads on first open" in text and "modules.json" in text and "CHAPTER_PACKS" in text
