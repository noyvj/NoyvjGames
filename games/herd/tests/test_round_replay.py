"""F-3 round replay: one frame per round from the per-round record, the words for it, and the markup wiring."""
import json

from pagefiles import page_text


def _play(game_env):
    game_env.grow_herd()
    game_env.grow_herd()
    game_env.farm.invest_decoupling("feed")
    game_env.advance_round()


def test_replay_frame_reads_the_round_record(game_env):
    _play(game_env)
    m = game_env.module
    frame = m.replay_frame(1)
    assert frame["round"] == 2 and frame["herd"] == 2 and frame["cows"] == 1
    assert frame["levers"] == ["Grow Herd", "Grow Herd", "Feed Additives"]
    first = m.replay_frame(0)
    assert first["herd"] == 0 and first["cows"] == 0 and first["levers"] == []
    assert m.replay_frame(2) is None and m.replay_frame(-1) is None


def test_replay_frame_names_the_advisor_choice(game_env):
    _play(game_env)
    game_env.farm.policy_history.append([1, "cash", "subsidy"])
    assert game_env.module.replay_frame(1)["advisor"] == ["Chose Cash bonus over Decoupling subsidy"]


def test_replay_frame_without_a_record_has_no_invented_numbers(game_env):
    _play(game_env)
    game_env.farm.round_records[1] = None
    frame = game_env.module.replay_frame(1)
    assert frame["herd"] is None and frame["coupling"] is None and frame["pressure"] is None
    assert frame["cows"] is None and frame["wisps"] is None
    assert isinstance(frame["funds"], float) and isinstance(frame["methane"], float)


def test_replay_text_and_markers(game_env):
    m = game_env.module
    frame = {"round": 3, "funds": 250.4, "methane": 12.6, "herd": 4, "coupling": 0.8123, "pressure": 0.05,
             "wisps": 0.5, "cows": 2}
    assert m.replay_text(frame) == (
        "Round 3: herd 4, funds 250, methane 13, coupling 0.81, pressure haze 5% income loss, wisps 50%, cows shown 2 of 5"
    )
    blank = dict(frame, herd=None, coupling=None, pressure=None, wisps=None, cows=None)
    text = m.replay_text(blank)
    assert "herd not recorded" in text and "cows shown not recorded of 5" in text
    assert m.replay_marker_items({"levers": ["Grow Herd"], "advisor": ["Chose Cash bonus over Decoupling subsidy"]}) == [
        "Bought Grow Herd", "Chose Cash bonus over Decoupling subsidy"]
    assert m.replay_marker_items({"levers": [], "advisor": []}) == ["Nothing bought this round."]


def test_render_and_slider(game_env):
    _play(game_env)
    m = game_env.module
    m.render()
    els = game_env.elements
    assert "Round 2: herd 2" in els["round-replay-readout"].innerText
    assert "cows shown 1 of 5" in els["round-replay-readout"].innerText
    assert els["round-replay-slider"].getAttribute("max") == "1"
    els["round-replay-slider"].value = "0"
    m.on_replay_slide()
    assert els["round-replay-readout"].innerText.startswith("Round 1: herd 0")
    assert "Nothing bought this round." in els["round-replay-markers"].innerHTML
    assert els["round-replay-gauge"].innerHTML.startswith("<svg")


def test_advancing_returns_the_replay_to_the_newest_round(game_env):
    _play(game_env)
    m = game_env.module
    game_env.elements["round-replay-slider"].value = "0"
    m.on_replay_slide()
    assert m.runstate.replay_index == 0
    game_env.advance_round()
    m.on_advance_round()
    assert m.runstate.replay_index is None


def test_replay_markup_and_desktop_window():
    page = page_text("index.html")
    for element_id in ("round-replay-slider", "round-replay-readout", "round-replay-gauge", "round-replay-markers"):
        assert f'id="{element_id}"' in page
    assert 'id="round-replay-slider" min="0"' in page and 'type="range"' in page.split('id="round-replay-slider"')[0][-40:]
    from pathlib import Path
    config = json.loads((Path(__file__).resolve().parent.parent / "pc-config.json").read_text(encoding="utf-8"))
    windows = [c for c in config["composites"] if c["id"] == "pc-collection-panel"] if "composites" in config else []
    assert windows and "#round-replay" in windows[0]["members"]
