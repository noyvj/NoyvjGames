"""R4-PW-30: the checklist is only as honest as the data: every game's achievement says what to do."""

import json
from pathlib import Path

GAMES = Path(__file__).resolve().parents[2] / "games"


def test_every_achievement_states_its_requirement():
    files = sorted(GAMES.glob("*/achievements.json"))
    assert len(files) > 50
    problems = []
    for path in files:
        items = json.loads(path.read_text(encoding="utf-8"))["achievements"]
        ids = [a["id"] for a in items]
        if len(ids) != len(set(ids)):
            problems.append(f"{path.parent.name}: duplicate ids")
        problems += [f"{path.parent.name}/{a['id']}: no requirement text" for a in items
                     if not str(a.get("description", "")).strip() or str(a.get("description")).strip() in ("?", "???")]
    assert problems == []
