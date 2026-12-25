"""aftermath_views.py: the snapshot the Desktop and phone view helpers read, past-run lessons and the bed-time buy."""
import json


def _finish_run(env):
    env.invest_resilience()
    while not env.run.is_complete():
        env.resolve_event()


def test_snapshot_lists_the_schedule_the_skills_and_the_codex(game_env):
    state = json.loads(game_env.module.views_state())
    assert [c["n"] for c in state["cards"]] == [1, 2, 3, 4, 5, 6, 7]
    assert state["cards"][0]["state"] == "next" and state["cards"][0]["brings"]
    assert {r["label"] for r in state["cards"][0]["reducers"]} >= {"Climate Hardening (+20%)", "Early Warning Systems (+10%)"}
    assert len(state["skills"]) == 7 and state["next_skill"]["cost"] == 3
    assert state["past"] == [] and len(state["codex"]) == 7


def test_a_fogged_event_gives_away_nothing(game_env):
    game_env.run.set_fog(True)
    cards = json.loads(game_env.module.views_state())["cards"]
    assert cards[1]["fogged"] and "type" not in cards[1] and "brings" not in cards[1]


def test_a_finished_run_is_logged_with_its_date_and_skills(game_env):
    game_env.skill_tree.unlocked.add("early_warning")
    _finish_run(game_env)
    state = json.loads(game_env.module.views_state())
    row = state["past"][0]
    assert len(row["date"]) == 10 and row["prevented"] > 0 and row["resilience"] == 1 and len(row["events"]) == 7
    assert next(s for s in state["skills"] if s["id"] == "early_warning")["used_runs"] == [1]
    lessons = json.loads(game_env.module.run_lessons(1))
    assert [lesson["title"] for lesson in lessons] == ["Your worst hit", "Your best defence", "Your build"]
    assert json.loads(game_env.module.run_lessons(99)) == []


def test_an_old_log_without_date_or_skills_still_reads(game_env):
    game_env.module.run_log_history.append({"run_number": 3, "score": 5, "event_log": []})
    state = json.loads(game_env.module.views_state())
    assert state["past"][-1]["date"] == "" and state["past"][-1]["events"] == []


def test_bedtime_buy_takes_one_unit_whatever_the_step_is(game_env):
    game_env.module.set_invest_step("max")
    kind = game_env.module.recommendation()["kind"]
    game_env.module.bedtime_invest(kind)
    assert game_env.run.resilience_capacity + game_env.run.growth_capacity == 1
    assert game_env.module.invest_step == "max"
    game_env.module.bedtime_invest("nonsense")
    assert game_env.run.resilience_capacity + game_env.run.growth_capacity == 1
