"""RES-9: the committed catalogue matches the repo, and says what is built and what has a door."""

import importlib.util
import json
import os

from resident import catalog, wishes

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(REPO, "scripts", "generate-resident-catalog.py")


def generator():
    spec = importlib.util.spec_from_file_location("resident_catalog_gen", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_committed_catalogue_is_up_to_date():
    gen = generator()
    with open(gen.OUT, "r", encoding="utf-8") as handle:
        committed = handle.read()
    assert committed == gen.render(gen.build()), "run: python3 scripts/generate-resident-catalog.py"


def test_every_current_and_planned_game_is_in_it():
    gen = generator()
    games = dict((g["slug"], g) for g in catalog.load())
    assert set(gen.table_rows()) <= set(games) and set(gen.plans()) <= set(games)
    assert "resident" not in games and len(games) >= 40
    for game in games.values():
        assert game["name"] and game["pitch"] and game["how"], game["slug"]
        assert len(game["pitch"]) <= gen.LIMIT + 1 and len(game["how"]) <= gen.LIMIT + 1
        assert "**" not in game["pitch"] + game["how"] and "](" not in game["pitch"] + game["how"]
        assert game["built"] == os.path.exists(os.path.join(REPO, "games", game["slug"], "index.html"))
    assert [s for s, g in games.items() if g["adapter"]] == ["signal"]
    assert games["signal"]["built"] and any(not g["built"] for g in games.values())


def test_the_generator_reads_the_table_and_the_plans(tmp_path, monkeypatch):
    gen = generator()
    (tmp_path / "planning").mkdir()
    (tmp_path / "CLAUDE.md").write_text("## Current games\n| Slug | Name | Status |\n|--|--|--|\n| old | Old (working title) | Done |\n\n## Next\n")
    (tmp_path / "planning" / "new-thing-plan.md").write_text(
        "# New Thing (slug `new-thing`)\n\nPitch: a **small** [idea](x).\n\n## 2. Core rules\n- One rule.\n- Two rules.\n- Three.\n")
    (tmp_path / "planning" / "resident-plan.md").write_text("# The resident\n")
    monkeypatch.setattr(gen, "ROOT", str(tmp_path))
    games = gen.build()["games"]
    found = [(g["slug"], g["name"], g["built"], g["listed"]) for g in games]
    assert found == [("new-thing", "New Thing", False, False), ("old", "Old", False, True)]
    assert games[0]["pitch"] == "a small idea." and games[0]["how"] == "One rule. Two rules."
    assert gen.main(["--check"]) == 1


def test_a_broken_catalogue_is_just_empty(tmp_path):
    assert catalog.load(str(tmp_path)) == []
    (tmp_path / "catalog.json").write_text(json.dumps({"games": [1, {"slug": "a"}]}))
    assert catalog.load(str(tmp_path)) == []


def test_game_wishes_come_from_the_catalogue():
    import random
    games = catalog.load()
    offered = [slug for slug, _n, _w in wishes.game_wishes(games, random.Random(1))]
    assert offered[0] == "station-medic" and len(offered) == 1 + wishes.CATALOG_CHOICES
    assert "signal" not in offered and set(offered) <= set(g["slug"] for g in games if g["built"])
