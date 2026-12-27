"""The checks every builder's workshop puzzle shares (planning/workshop-plan.md). A game's tests/test_workshop.py does
`from workshop_checks import *`; its tests/conftest.py gives the `kit` fixture: (game module, rules module, game folder)."""

import json
import re
from datetime import date

import workshop_core

__all__ = [
    "test_every_level_has_a_name_a_reward_and_an_id_of_its_own",
    "test_every_level_is_proved_solvable",
    "test_the_suggestion_ladder_leads_to_a_solved_board",
    "test_hard_has_no_answer_step_and_easy_opens_two",
    "test_undo_clear_next_and_choosing_a_level",
    "test_a_save_round_trips_and_a_fresh_game_saves_nothing",
    "test_junk_saves_and_junk_requests_are_harmless",
    "test_every_achievement_can_be_earned",
    "test_the_manifest_matches_the_engine",
    "test_the_smoke_actions_are_understood_and_never_break_the_state",
    "test_the_page_has_every_id_the_kit_looks_up",
    "test_the_page_loads_every_engine_module_in_order",
    "test_changelog_and_keyboard_help",
]


def call(game, action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(game):
    call(game, "difficulty", level="normal")
    return call(game, "reset")


def solve_by_suggestions(game):
    """Open all three suggestion steps on the current level and take the answer."""
    for _ in range(3):
        call(game, "hint")
    return call(game, "show")


def test_every_level_has_a_name_a_reward_and_an_id_of_its_own(kit):
    game, rules, _ = kit
    levels = game.workshop.levels
    for key in ("id", "name", "reward"):
        assert len({lv[key] for lv in levels}) == len(levels), key
    assert len(levels) >= 20 and len({len(c["levels"]) for c in rules.CHAPTERS}) == 1


def test_every_level_is_proved_solvable(kit):
    game, rules, _ = kit
    for level in game.workshop.levels:
        board = rules.start(level)
        assert not rules.solved(level, board), level["id"]
        done = rules.answer(level, board)
        assert rules.solved(level, done), level["id"]
        assert rules.clean(level, json.loads(json.dumps(done))) == done, level["id"]
        assert rules.clean(level, json.loads(json.dumps(board))) == board, level["id"]
        if game.workshop.has_best:
            assert rules.score(level, done) <= rules.par(level), level["id"]


def test_the_suggestion_ladder_leads_to_a_solved_board(kit):
    game, rules, _ = kit
    fresh(game)
    for level in game.workshop.levels:
        view = call(game, "level", id=level["id"])
        assert view["hint"]["can_ask"] and view["hint"]["rung"] == 0
        assert not call(game, "show")["ok"]
        view = call(game, "hint")
        assert view["hint"]["nudge"] and not view["hint"]["hint"]
        view = call(game, "hint")
        assert view["hint"]["hint"] and not view["hint"]["answer"]
        view = call(game, "hint")
        assert view["hint"]["answer"] and not view["hint"]["can_ask"]
        view = call(game, "show")
        assert view["ok"] and view["level"]["done_now"] and view["level"]["solved"], level["id"]
    assert view["totals"]["solved"] == len(game.workshop.levels)


def test_hard_has_no_answer_step_and_easy_opens_two(kit):
    game, _, _ = kit
    fresh(game)
    call(game, "difficulty", level="hard")
    call(game, "hint")
    call(game, "hint")
    view = call(game, "hint")
    assert not view["ok"] and not view["hint"]["answer"] and not call(game, "show")["ok"]
    fresh(game)
    call(game, "difficulty", level="easy")
    assert call(game, "hint")["hint"]["rung"] == 2
    call(game, "difficulty", level="normal")
    assert not call(game, "difficulty", level="silly")["ok"]


def test_undo_clear_next_and_choosing_a_level(kit):
    game, rules, _ = kit
    view = fresh(game)
    first = view["level"]["id"]
    assert not view["can_undo"] and not call(game, "undo")["ok"] and not call(game, "clear")["ok"]
    view = solve_by_suggestions(game)
    assert view["can_undo"]
    view = call(game, "undo")
    assert view["ok"] and not view["level"]["done_now"] and view["level"]["solved"], "a solve is never taken back"
    call(game, "show")
    view = call(game, "clear")
    assert view["ok"] and not view["level"]["done_now"]
    assert call(game, "undo")["level"]["done_now"]
    assert call(game, "next")["level"]["id"] == game.workshop.levels[1]["id"]
    assert call(game, "level", id=first)["level"]["id"] == first
    assert not call(game, "level", id="nowhere")["ok"] and not call(game, "level", id=7)["ok"]


def test_a_save_round_trips_and_a_fresh_game_saves_nothing(kit):
    game, rules, _ = kit
    fresh(game)
    assert game.get_state() == {}
    levels = game.workshop.levels
    call(game, "level", id=levels[2]["id"])
    solve_by_suggestions(game)
    call(game, "level", id=levels[4]["id"])
    call(game, "hint")
    saved = json.loads(json.dumps(game.get_state()))
    before = call(game, "open")
    fresh(game)
    game.load_state(saved)
    assert json.loads(json.dumps(game.get_state())) == saved
    after = call(game, "open")
    for key in ("board", "totals", "hint", "level"):
        assert after[key] == before[key], key
    assert game.workshop.upgrades() == [levels[2]["reward"]]


def test_junk_saves_and_junk_requests_are_harmless(kit):
    game, rules, _ = kit
    fresh(game)
    level = game.workshop.levels[0]["id"]
    for junk in (None, 3, "x", [], {"work": 4}, {"work": {level: 7}}, {"work": {level: {"nonsense": True}}, "solved": "all"},
                 {"solved": ["zz", 4], "rungs": {level: 9}, "moves": -4, "current": 12, "best": [level]}):
        game.load_state(junk)
        assert call(game, "open")["totals"]["solved"] == 0
        assert game.get_state() == {}, junk
    for raw in ("not json", "[]", "3"):
        assert "error" in json.loads(game.handle(raw))
    assert "error" in call(game, "dance")
    for request in ({}, {"do": None}, {"do": "place", "r": "x"}, {"do": "place", "piece": [], "r": 0, "c": 0}):
        before = game.get_state()
        view = call(game, "move", **request)
        assert view["ok"] is False and game.get_state() == before, request


def test_every_achievement_can_be_earned(kit):
    game, rules, _ = kit
    fresh(game)
    for level in game.workshop.levels[:5]:            # five by hand first: no suggestion opened
        call(game, "level", id=level["id"])
        game.workshop._keep(rules.answer(level, rules.start(level)))
    for level in game.workshop.levels[5:]:
        call(game, "level", id=level["id"])
        solve_by_suggestions(game)
    view = call(game, "open")
    missing = [a["id"] for a in view["achievements"] if not a["earned"]]
    assert not missing, missing
    assert len(view["achievements"]) >= 8 and game.get_state()["achievements_earned"] == [a["id"] for a in view["achievements"]]


def test_the_manifest_matches_the_engine(kit):
    game, rules, folder = kit
    manifest = json.loads((folder / "achievements.json").read_text(encoding="utf-8"))
    assert manifest == game.workshop.manifest(folder.name)
    assert set(rules.LABELS) == {a["id"] for a in manifest["achievements"]}


def test_the_smoke_actions_are_understood_and_never_break_the_state(kit):
    game, rules, folder = kit
    from shared_state import fuzz_requests
    register = json.loads((folder / "register.json").read_text(encoding="utf-8"))
    fresh(game)
    for request in register["smoke_actions"]:
        assert "error" not in json.loads(game.handle(json.dumps(request))), request
    moved = 0
    for seed in range(4):
        fresh(game)
        result = fuzz_requests(lambda r: json.loads(game.handle(json.dumps(r))), game.get_state,
                               lambda rng, last: dict(rng.choice(register["smoke_actions"])), seed, register["smoke_steps"], check_every=1)
        assert not result["errors"], (seed, result["errors"][:3])
        moved += call(game, "open")["totals"]["moves"]
    assert moved > 0, "the smoke actions never made a move"


def _text(folder, name):
    return (folder / name).read_text(encoding="utf-8")


def test_the_page_has_every_id_the_kit_looks_up(kit):
    _, _, folder = kit
    html = _text(folder, "index.html")
    ids = set(re.findall(r'(?<![-\w])id="([^"]+)"', html))
    shared = folder.parent.parent / "shared"
    script = (shared / "workshop-kit.js").read_text(encoding="utf-8") + (shared / "workshop-settings.js").read_text(encoding="utf-8")
    used = set(re.findall(r'(?:\$|setText)\("([^"]+)"', script)) - {"turn-button"}
    used = {i for i in used if not i.endswith("-")}   # built from parts, e.g. "hint-" + name
    assert used and not used - ids, used - ids
    for name in ("reduced-motion-checkbox", "effects-checkbox", "high-contrast-checkbox", "theme-setting-button", "reset-button"):
        assert name in ids
    for selector in re.findall(r'selector: "#([\w-]+)"', _text(folder, "board.js")):
        assert selector in ids, selector
    for panel in re.findall(r'<section id="([^"]+-panel)"', html):
        assert re.search(r'<section id="%s"[^>]*aria-label(?:ledby)?="[^"]+"' % panel, html), panel


def test_the_page_loads_every_engine_module_in_order(kit):
    _, _, folder = kit
    block = _text(folder, "board.js").split("modules: [")[1].split("]")[0]
    listed = re.findall(r'"([^"]+\.py)"', block)
    assert set(listed) == {p.name for p in folder.glob("*.py")} - {"game.py"}
    seen = set()
    local = {n[:-3] for n in listed}
    for name in listed:
        for other in re.findall(r"^(?:import|from) (\w+)", _text(folder, name), re.M):
            assert other not in local or other in seen, (name, other)
        seen.add(name[:-3])


def test_changelog_and_keyboard_help(kit):
    _, _, folder = kit
    entries = json.loads(_text(folder, "changelog.json"))["changelog"]
    assert entries and all(date.fromisoformat(e["date"]) and len(e["entry"]) > 40 for e in entries)
    assert [e["date"] for e in entries] == sorted((e["date"] for e in entries), reverse=True)
    html = _text(folder, "index.html")
    block = html.split("KeyboardShortcuts.init(")[1].split("</script>")[0]
    pairs = re.findall(r'toggle: "([^"]+)", panel: "([^"]+)"', block)
    for toggle, panel in pairs:
        assert re.search(r'id="%s"[^>]*aria-controls="%s"' % (toggle, panel), html), toggle
    assert {p for _, p in pairs} == set(re.findall(r'<section id="([^"]+-panel)"[^>]*\bhidden\b', html))
    assert workshop_core.RUNGS == 3
