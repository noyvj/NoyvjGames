"""QI-55: every strategy note is checked by running the game, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

NOTES = json.loads((Path(__file__).resolve().parents[1] / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _run(env, resources=None, run_number=1):
    run = env.module.RunState(run_number=run_number)
    if resources is not None:
        run.resources = resources
    return run


def check_empty(env):
    run = _run(env)
    assert run.resources == 200 and len(run.schedule) == 7
    left = []
    while not run.is_complete():
        run.resolve_next_event()
        left.append(run.resources)
    assert left[4] > 0 and left[5] == 0


def check_growth(env):
    run = _run(env)
    assert run.growth_cost() == 20
    run.invest_growth()
    pays = run.growth_income()
    assert pays == 8 and 2 * pays < 20 < 3 * pays


def check_resilience(env):
    run = _run(env, 10_000)
    seen = [run.mitigation_fraction()]
    for _ in range(20):
        run.invest_resilience()
        seen.append(run.mitigation_fraction())
    assert all(abs(seen[n] - min(0.85, 0.05 * n)) < 1e-9 for n in range(21))


def check_flawless(env):
    for units, severity_ok in ((16, False), (17, True)):
        run = _run(env, 10_000)
        for _ in range(units):
            run.invest_resilience()
        run.resolve_next_event()
        assert env.module.entry_is_flawless(run.event_log[0]) is severity_ok
    entry = dict(run.event_log[0], damage=run.event_log[0]["damage"] * 1.05)
    assert not env.module.entry_is_flawless(entry)
    assert env.module.FLAWLESS_BONUS_KNOWLEDGE == 1


def check_knowledge(env):
    for resources, points in ((0, 1), (20, 1), (100, 5), (200, 10)):
        run = _run(env, resources)
        assert run.knowledge_points_earned() == points


def check_order(env):
    run = _run(env)
    assert run.schedule == ["flood", "heatwave", "supply_chain", "storm", "infrastructure_failure", "flood", "civil_unrest"]
    assert max(run.schedule, key=env.module.EVENT_BASE_DAMAGE.get) == "storm"
    assert [run.severity_at(i) for i in range(7)] == [1.0] * 7
    assert _run(env, run_number=2).schedule == run.schedule


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_empty(game_env):
    check_empty(game_env)


def test_growth(game_env):
    check_growth(game_env)


def test_resilience(game_env):
    check_resilience(game_env)


def test_flawless(game_env):
    check_flawless(game_env)


def test_knowledge(game_env):
    check_knowledge(game_env)


def test_order(game_env):
    check_order(game_env)
