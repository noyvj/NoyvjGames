"""B-23: the save carries a read-only `summary` list for the hub's Climate Steward page (honest, already computed
numbers only; never read back on load)."""

import math


def assert_valid_summary(summary):
    assert isinstance(summary, list) and 1 <= len(summary) <= 4
    for item in summary:
        assert isinstance(item["label"], str) and 1 <= len(item["label"]) <= 40
        if "text" in item:
            assert isinstance(item["text"], str) and 1 <= len(item["text"]) <= 12
        else:
            assert isinstance(item["value"], (int, float)) and not isinstance(item["value"], bool)
            assert math.isfinite(item["value"])
        assert isinstance(item["unit"], str) and len(item["unit"]) <= 12
        if "note" in item:
            assert isinstance(item["note"], str) and len(item["note"]) <= 80


def by_label(summary):
    return {i["label"]: i for i in summary}


def test_fresh_game_has_a_valid_summary(game_env):
    m = game_env.module
    s = m.get_state()["summary"]
    assert_valid_summary(s)
    rows = by_label(s)
    assert rows["Best clean share in a round"]["value"] == 0 and rows["Best clean share in a round"]["unit"] == "%"
    assert rows["Operator grade"]["text"] == (m.state.benchmark_grade() or "-")
    assert rows["Grid resilience"]["value"] == m.state.resilience_score()


def test_best_clean_share_is_the_best_round_so_far(game_env):
    m = game_env.module
    m.state.clean_fraction_log[:] = [0.25, 0.8, 0.5]
    assert by_label(m.get_state()["summary"])["Best clean share in a round"]["value"] == 80
    assert_valid_summary(m.get_state()["summary"])


def test_summary_is_ignored_on_load(game_env):
    m = game_env.module
    data = m.get_state()
    data["summary"] = [{"label": "x", "value": 999, "unit": ""}]
    assert m.load_state(data) is not False
    assert all(i.get("value") != 999 for i in m.get_state()["summary"])
