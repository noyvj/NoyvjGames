"""C-29 instant replay share code: a run is noted as short tokens, written as a checked code, and played back on a grid of
its own in a read-only viewer that ends with the grade and says when the replay differs from what the code claims."""
import copy
import json
from pathlib import Path

import run_code

from .pagefiles import page_text


def _play(game_env, plan, seed="GRID-BCDFG"):
    s = game_env.state
    s.seed = seed
    for built in plan:
        for plant in built:
            assert s.build_plant(plant)
        game_env.advance_round()
    return s


PLAN = [["coal", "gas", "wind"], ["solar", "wind"], [], ["hydro"]]


def test_actions_are_noted_by_round_and_an_undo_takes_the_build_back(game_env):
    s = game_env.state
    assert s.replay_log == []
    s.build_plant("coal")
    s.build_plant("wind")
    assert s.replay_log == ["1B0", "1B4"]
    assert s.undo_last_build() is True
    assert s.replay_log == ["1B0"]
    s.retire_plant("coal")
    s.build_plant("gas")
    s.maintain_plant("gas")
    assert s.replay_log == ["1B0", "1R0", "1B1", "1M1"]
    s.advance_round()
    s.build_plant("solar")
    assert s.replay_log[-1] == "2B3"
    s.funds = 0
    assert s.build_plant("hydro") is False and s.replay_log[-1] == "2B3"  # a failed action is not noted


def test_scheduled_maintenance_is_noted_at_the_round_it_ran(game_env):
    s = game_env.state
    s.build_plant("coal")
    s.set_maintenance_schedule("coal", 3)
    for _ in range(3):
        s.advance_round()
    assert "3M0" in s.replay_log


def test_the_log_saves_only_when_used_and_is_validated(game_env):
    m = game_env.module
    assert "replay_log" not in m.get_state()
    s = game_env.state
    s.build_plant("coal")
    data = m.get_state()
    assert data["replay_log"] == ["1B0"]
    m.runstate.state = m.GridState()
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert m.state.replay_log == ["1B0"]
    bad = copy.deepcopy(data)
    bad["replay_log"] = ["1B0", "x", "0B1", "5Z2", "2B9", 7, "12R6"]
    m.load_state(bad)
    assert m.state.replay_log == ["1B0", "12R6"]
    bad["replay_log"] = "no"
    m.load_state(bad)
    assert m.state.replay_log == []


def test_make_a_code_then_read_it_and_replay_to_the_same_result(game_env):
    m = game_env.module
    s = _play(game_env, PLAN)
    code, why = m.make_code()
    assert why == "" and code.startswith("RUN-GRID-")
    found = run_code.decode(code, "grid")
    assert found["mode"] == "replay" and found["seed"] == "GRID-BCDFG" and found["stats"][0] == 0
    parts, reason = m.read_code(code)
    assert reason == "" and parts["rounds"] == 4 and parts["scenario"] == "standard"
    assert parts["groups"] == ["B0B1B4", "B3B4", "", "B5"]
    result = m.play_replay(parts)
    assert len(result["lines"]) == 4 and result["lines"][0].startswith("Round 1:")
    assert result["grade"] == (s.benchmark_grade() or "F") and result["score"] == int(round(s.score()))
    assert result["match"] is True
    assert "That matches what the code claims." in m.result_text(parts, result)


def test_a_replay_that_differs_from_the_claim_says_so(game_env):
    """A run that used a lever the replay does not cover (a policy, demand response, grants, career perks) ends differently
    from what its code claims; the viewer shows both. Here the claim is forged: grade F, score 0."""
    m = game_env.module
    _play(game_env, PLAN)
    body = "GRIDRP1:BCDFG:0:4:F0:B0B1B4/B3B4//B5"
    parts, reason = m.read_code(body + ":" + m._check(body))
    assert reason == "" and (parts["grade"], parts["score"]) == ("F", 0)
    result = m.play_replay(parts)
    text = m.result_text(parts, result)
    assert result["match"] is False and result["grade"] != "F"
    assert "The code claims grade F, score 0" in text and "does not cover" in text


def _old_code(m, body="GRIDRP1:BCDFG:0:4:A100:B0B1B4/B3B4//B5"):
    return body + ":" + m._check(body)


def test_old_grid_codes_still_replay(game_env):
    m = game_env.module
    s = _play(game_env, PLAN)
    grade, score = s.benchmark_grade() or "F", int(round(s.score()))
    parts, reason = m.read_code(_old_code(m, f"GRIDRP1:BCDFG:0:4:{grade}{score}:B0B1B4/B3B4//B5").lower())
    assert reason == "" and m.play_replay(parts)["match"] is True


def test_forged_shared_codes_are_refused(game_env):
    m = game_env.module
    base = {"game": "grid", "seed": "GRID-BCDFG", "mode": "replay", "score": 90, "stats": [0, 0]}
    for change in (
        {"data": [1, 99]}, {"data": [2, 1]}, {"data": [0]}, {"data": [101] + [255] * 100}, {"data": [1], "stats": [9, 0]},
        {"data": [1], "stats": [0, 5]}, {"data": [1], "score": 101}, {"data": [1], "mode": "scen"}, {"data": None},
        {"data": [1], "seed": None}, {"data": [1] + [0] * 301},
    ):
        parts, reason = m.read_code(run_code.encode({**base, **change}))
        assert parts is None and reason, change


def test_bad_codes_are_refused_with_a_plain_reason(game_env):
    m = game_env.module
    _play(game_env, PLAN)
    good = _old_code(m)
    typo = good[:-2] + ("AA" if not good.endswith("AA") else "BB")
    for text, word in (
        ("", "Paste a replay code"), ("x" * 3000, "too long"), ("hello", "does not look like"),
        (typo, "typing mistake"), (None, "Paste a replay code"),
    ):
        parts, reason = m.read_code(text)
        assert parts is None and word in reason, (text, reason)
    body = "GRIDRP1:BCDFG:9:4:A100:B0"
    forged = body + ":" + m._check(body)
    assert "outside the allowed range" in m.read_code(forged)[1]
    body = "GRIDRP1:BCDFG:0:2:A100:B0/B1/B2"
    assert "outside the allowed range" in m.read_code(body + ":" + m._check(body))[1]
    parts, reason = m.read_code(good.lower())
    assert parts is not None and reason == ""


def test_no_code_before_a_round_in_the_sandbox_or_for_custom_starts_and_levels(game_env):
    m = game_env.module
    assert m.make_code()[0] is None and "at least one round" in m.make_code()[1]
    s = _play(game_env, [["coal"]])
    s.custom_scenario = dict(m.CUSTOM_DEFAULT)
    assert "ordinary scenarios" in m.make_code()[1]
    s.custom_scenario = None
    s.campaign_level = "island"
    assert "ordinary scenarios" in m.make_code()[1]
    s.campaign_level = ""
    assert m.make_code()[0] is not None
    m.sandbox_enter()
    assert "sandbox" in m.make_code()[1]
    m.sandbox_leave()


def test_the_viewer_never_touches_the_running_game(game_env):
    m = game_env.module
    s = _play(game_env, PLAN)
    code, _ = m.make_code()
    before = copy.deepcopy(m.get_state())
    m.show_replay(code)
    assert m.state is s and m.get_state() == before
    assert s.seed == "GRID-BCDFG" and s.round_number == 5


def test_the_panel_end_to_end(game_env):
    el = game_env.elements
    m = game_env.module
    _play(game_env, PLAN)
    m.render()
    assert el["replay-slider"].hidden is True and "Make a code" in el["replay-note"].innerText
    assert el["replay-summary"].innerText == "Replay code: 6 action(s) noted"
    el["replay-make-button"].dispatch("click", None)
    code = el["replay-code"].value
    assert code.startswith("RUN-GRID-") and "Code made" in el["replay-note"].innerText
    el["replay-code"].value = ""
    el["replay-watch-button"].dispatch("click", None)
    assert "Paste a replay code" in el["replay-note"].innerText and el["replay-readout"].hidden is True
    el["replay-code"].value = code
    el["replay-slider"].value = "1"  # the page's own starting value: a new replay must still open on its last round
    el["replay-watch-button"].dispatch("click", None)
    assert el["replay-readout"].hidden is False and el["replay-readout"].innerText.startswith("Round 4:")
    assert el["replay-slider"].max == "4" and el["replay-result"].innerText.startswith("Replay ends with grade")
    el["replay-slider"].value = "2"
    el["replay-slider"].dispatch("input", None)
    assert el["replay-readout"].innerText.startswith("Round 2:")
    el["replay-code"].value = code[:-1] + ("A" if code[-1] != "A" else "B")  # one wrong check character
    el["replay-watch-button"].dispatch("click", None)
    assert "typing mistake" in el["replay-note"].innerText and el["replay-slider"].hidden is True


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("replay-panel", "replay-summary", "replay-note", "replay-code", "replay-make-button", "replay-copy-button", "replay-watch-button", "replay-slider", "replay-readout", "replay-result"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-replay-panel" and "#replay-panel" in c["members"] for c in config["composites"])


def test_a_real_seed_with_digits_makes_a_code_and_replays(game_env):
    """Run seeds use letters AND digits (GRID-K7F2Q); a first version only accepted letters (found in the browser)."""
    m = game_env.module
    s = _play(game_env, PLAN, seed="GRID-K7F2Q")
    code, why = m.make_code()
    assert why == "" and run_code.decode(code)["seed"] == "GRID-K7F2Q"
    parts, reason = m.read_code(code.lower())
    assert reason == "" and parts["seed"] == "K7F2Q"
    result = m.play_replay(parts)
    assert result["match"] is True and result["score"] == int(round(s.score()))
