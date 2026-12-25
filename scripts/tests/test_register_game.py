"""scripts/register_game.py is idempotent: a dry run over games that are already on the hub finds nothing
to do (so the anchors it edits by are all still where it looks) and says so."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("register_game", ROOT / "scripts" / "register_game.py")
rg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rg)

SLUGS = sorted(p.parent.name for p in (ROOT / "games").glob("*/register.json")
               if f'href="games/{p.parent.name}/index.html"' in (ROOT / "index.html").read_text(encoding="utf-8"))


@pytest.mark.parametrize("slug", SLUGS)
def test_a_dry_run_on_a_registered_game_changes_nothing_and_says_so(slug, capsys):
    rg.changes.clear()
    assert rg.main([slug, "--dry-run"]) == 0
    assert "(none: already registered)" in capsys.readouterr().out
