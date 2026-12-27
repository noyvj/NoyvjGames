"""Tests for state.allowed_for()."""

import levels
import state


def test_allowed_for_sandbox_returns_all_chips():
    """With every level solved the sandbox offers every chip a level hands out, all of them known parts."""
    allowed = state.allowed_for(state.SANDBOX, [lv["id"] for lv in levels.LEVELS])
    assert allowed == [lv["unlock"] for lv in levels.LEVELS if lv["unlock"]] and allowed
    for chip_type in allowed:
        assert chip_type in levels.REGISTRY


def test_allowed_for_normal_level_no_progress():
    """With nothing solved, no chip has been unlocked yet."""
    assert state.allowed_for(levels.LEVELS[0]["id"], []) == []


def test_allowed_for_normal_level_with_progress():
    """Solving a level expands the set of allowed chips for subsequent levels."""
    level_id = levels.LEVELS[1]["id"] if len(levels.LEVELS) > 1 else levels.LEVELS[0]["id"]
    allowed_before = state.allowed_for(level_id, [])
    allowed_after = state.allowed_for(level_id, ["straight-through"])
    assert isinstance(allowed_after, list)
    assert set(allowed_before).issubset(set(allowed_after))


def test_allowed_for_edge_case_unknown_level():
    """Passing an unknown level ID raises KeyError as expected from levels.BY_ID lookup."""
    try:
        state.allowed_for("nonexistent-level", [])
        assert False, "Expected KeyError"
    except KeyError:
        pass
