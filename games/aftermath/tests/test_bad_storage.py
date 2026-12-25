"""QA-2: damaged records in the browser's storage, or in a pasted progress code, are cleaned, never a crash."""

import base64
import json

import pytest

BAD_VALUES = [
    "not json", "5", "true", "null", '"text"', "[1, 2]", '{"a": 1}', "[{}]", '["x", null, 3]',
    "Infinity", "[Infinity, NaN]", '{"knowledge_points": "many", "unlocked": [1, "nope"], "lifetime_knowledge": null}',
    '{"knowledge_points": Infinity, "unlocked": 3}',
    '[{"run_number": 1, "score": 2, "event_log": [{"type": "meteor", "damage": 1}]}]',
    '[{"run_number": "one", "score": 2, "event_log": []}]',
]


def test_every_loader_survives_damaged_values(game_env):
    persist = __import__("aftermath_persist")
    tree = __import__("aftermath_skilltree").SkillTreeState
    achievements = __import__("aftermath_achievements")
    store = persist.localStorage
    loaders = [
        persist.load_highest_awarded_run, persist.load_legacy_events, persist.load_societal_memory,
        persist.load_curriculum_progress, persist.load_run_history, persist.load_legacy_event_counts,
        persist.load_run_log_history, persist.load_meta, tree.load, achievements.load_achievement_progress,
    ]
    keys = [
        persist.AWARDED_RUN_STORAGE_KEY, persist.LEGACY_STORAGE_KEY, persist.SOCIETAL_MEMORY_STORAGE_KEY,
        persist.CURRICULUM_STORAGE_KEY, persist.RUN_HISTORY_STORAGE_KEY, persist.LEGACY_COUNTS_STORAGE_KEY,
        persist.RUN_LOG_HISTORY_STORAGE_KEY, persist.META_STORAGE_KEY, "aftermath_skill_tree_v1",
        achievements.ACHIEVEMENT_PROGRESS_STORAGE_KEY,
    ]
    for raw in BAD_VALUES:
        for key in keys:
            store.setItem(key, raw)
        for load in loaders:
            load()
        persist.unsaved_progress()
    assert persist.load_run_history() == []
    assert persist.load_run_log_history() == []


def test_good_parts_of_a_damaged_record_are_kept(game_env):
    persist = __import__("aftermath_persist")
    assert persist.clean_scores([40, "x", None, 55.5]) == [40, 55.5]
    assert persist.clean_skill_data({"knowledge_points": 7, "unlocked": ["early_warning", "gone"]}) == (7, {"early_warning"}, 7)
    good = {"run_number": 2, "score": 30, "event_log": [{"type": "flood", "damage": 4}]}
    assert persist.clean_run_log([5, good])[0]["event_log"][0]["severity"] == 1.0


@pytest.mark.parametrize("bundle", [
    {"skill_tree": 4},
    {"skill_tree": {}, "highest_awarded_run": "soon"},
    {"skill_tree": {}, "achievement_progress": 3},
])
def test_an_unreadable_progress_code_is_refused(game_env, bundle):
    code = base64.b64encode(json.dumps(bundle).encode()).decode()
    assert game_env.module.import_progress_code(code) is False


def test_a_progress_code_with_junk_in_it_imports_the_good_parts_and_the_page_still_draws(game_env):
    bundle = {
        "skill_tree": {"knowledge_points": "x", "unlocked": ["early_warning", "gone", 4]},
        "run_history": [12, "x"], "legacy_events": ["flood", {}], "legacy_event_counts": {"flood": "x"},
    }
    code = base64.b64encode(json.dumps(bundle).encode()).decode()
    assert game_env.module.import_progress_code(code) is True
    assert game_env.module.run_history == [12]
    assert game_env.module.skill_tree.unlocked == {"early_warning"}
    game_env.module.render()
    assert game_env.module.progress_summary_text()


def _import(game_env, **bundle):
    bundle.setdefault("skill_tree", {"knowledge_points": 3, "unlocked": ["community_reserves"]})
    game_env.elements["progress-import-input"].value = base64.b64encode(json.dumps(bundle).encode()).decode()
    game_env.module.on_import_progress()


def test_a_fresh_run_still_pays_out_after_progress_from_elsewhere_is_imported(game_env):
    before = game_env.run.resources
    _import(game_env, highest_awarded_run=9)
    assert game_env.run.run_number == 10 and game_env.run.resources > before  # the imported tree's bonus too
    while not game_env.run.is_complete():
        game_env.resolve_event()
    assert game_env.module.skill_tree.knowledge_points > 3
    assert game_env.module.highest_awarded_run == 10


def test_importing_leaves_a_run_under_way_alone(game_env):
    game_env.invest_resilience()
    run = game_env.run
    _import(game_env, highest_awarded_run=9)
    assert game_env.run is run and run.run_number == 1


def test_a_full_store_never_breaks_a_marathon(game_env):
    extras = __import__("aftermath_extras")

    def full(key, value):
        raise RuntimeError("quota")

    game_env.local_storage.setItem = full
    assert json.loads(extras.start_marathon())["ok"] is True
    assert game_env.run.marathon
