"""AN-17: SOL's difficulty choice is page only (goals shown and help buttons)."""

import ast
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
MOUNT = (GAME_DIR / "goals-mount.js").read_text(encoding="utf-8")


def test_the_choice_is_wired_on_both_pages_before_the_goals_mount():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'id="difficulty-slot"' in html
        assert html.index("shared/difficulty.js") < html.index('src="goals-mount.js"')


def test_the_easy_opening_is_the_same_list_the_build_planner_suggests():
    rules = (GAME_DIR / "sol_rules.py").read_text(encoding="utf-8")
    suggested = ast.literal_eval(re.search(r"BUILD_PLAN_SUGGESTED = (\[.*?\])", rules, re.S).group(1))
    assert ast.literal_eval(re.search(r"var OPENING = (\[.*?\]);", MOUNT, re.S).group(1)) == suggested


def test_no_python_reads_the_difficulty_so_the_save_cannot_change():
    for path in GAME_DIR.glob("*.py"):
        assert "difficulty" not in path.read_text(encoding="utf-8").lower(), path.name
