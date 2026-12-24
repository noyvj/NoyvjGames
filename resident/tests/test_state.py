"""RES-2: the style table, the state file (schema, validation, corrupt-file fallback), memories, mood and bias rules."""

import json
import math

import pytest

from resident import state as st
from resident import styles


def sig(**kw):
    base = {"game": "signal", "mode": "daily_easy", "finished": True, "won": True, "par": 5, "pings_used": 5,
            "pings_vs_par": 0, "par_beaten": False, "fraction_solved": 1.0, "repeated_moves": 0,
            "boundary_moves": 0, "zero_readings": 0, "overlap_readings": 0, "moves_applied": 8,
            "moves_rejected": 0, "ping_log": [["E6", 0], ["F8", 1]]}
    base.update(kw)
    return base


# ------------------------------------------------------------------------------------------------ styles

def test_style_table_is_valid_and_ohm_is_the_optimizer():
    assert styles.validate_styles() == []
    w = styles.CHARACTERS["ohm"]["style"]
    assert w == "optimizer"
    ohm = styles.style_weights("optimizer")
    assert ohm["efficiency"] >= 0.9 and ohm["randomness"] <= 0.1 and ohm["exploit_seeking"] <= 0.15
    assert max(ohm, key=ohm.get) == "efficiency"
    assert set(ohm) == set(styles.STYLE_KEYS)


def test_no_character_has_a_built_in_dislike_and_grudges_can_be_noticed():
    for char in styles.CHARACTERS.values():
        assert "dislikes" not in char
        assert st.touches(char["grudge"]["key"], {"ping_log": [["A1", 0]]})


def test_the_style_names_in_the_plan_exist():
    for name in ("optimizer", "breaker", "chaos", "completionist", "explorer", "speedrunner", "storyteller", "planner", "cautious"):
        assert name in styles.STYLES
    assert styles.style_weights("nonsense") == styles.style_weights("optimizer")


WARY = {"key": "row_5", "label": "row 5", "strength": 0.3, "learned": True}


# ------------------------------------------------------------------------------------------------ defaults and schema

def test_default_state_is_valid_and_round_trips():
    s = st.default_state()
    clean, problems = st.validate_state(json.loads(json.dumps(s)))
    assert problems == [] and clean == s
    assert set(s["moods"]) == set(st.MOOD_KEYS) and all(0 <= v <= 1 for v in s["moods"].values())
    assert s["biases"]["favourite"]["game"] == "signal"
    assert s["biases"]["grudge"] and s["biases"]["dislikes"] == []


@pytest.mark.parametrize("junk", [None, 5, "text", [], [1, 2], {}, {"schema": "1"}, {"schema": True}, {"schema": 99}])
def test_unusable_input_falls_back_to_defaults(junk):
    s, problems = st.validate_state(junk)
    assert s == st.default_state() and problems


def test_a_state_with_bad_fields_keeps_the_good_ones():
    good = st.default_state()
    good["biases"]["dislikes"] = [dict(WARY)]
    good["moods"]["boredom"] = 0.9
    st.add_memory(good, "Pinged E5 and got a zero.", "signal", ["zero"])
    broken = json.loads(json.dumps(good))
    broken["moods"]["curiosity"] = "lots"
    broken["moods"]["attachment"] = 7
    broken["biases"]["dislikes"] = [{"key": "x"}, "nope", broken["biases"]["dislikes"][0]]
    broken["memories"].append({"id": "x1"})
    broken["history"]["sessions"] = -3
    broken["history"]["recent_modes"] = "daily_easy"
    s, problems = st.validate_state(broken)
    assert s["moods"]["boredom"] == 0.9
    assert s["moods"]["curiosity"] == st.default_state()["moods"]["curiosity"]
    assert s["moods"]["attachment"] == 1.0  # clamped
    assert len(s["biases"]["dislikes"]) == 1 and len(s["memories"]) == 1
    assert s["history"]["sessions"] == 0 and s["history"]["recent_modes"] == []
    assert problems


def test_nan_and_infinity_are_not_moods():
    s = st.default_state()
    base = dict(s["moods"])
    raw = json.dumps(dict(s, moods={"boredom": float("nan"), "curiosity": float("inf"), "attachment": -2}))
    cleaned, _ = st.validate_state(json.loads(raw))  # python's json accepts NaN/Infinity
    assert cleaned["moods"]["boredom"] == base["boredom"] and cleaned["moods"]["curiosity"] == base["curiosity"]
    assert cleaned["moods"]["attachment"] == 0.0
    assert all(math.isfinite(v) for v in cleaned["moods"].values())


def test_unknown_character_and_style_are_repaired():
    s, problems = st.validate_state({"schema": 1, "character": "zed", "style": "nonsense"})
    assert s["character"] == "ohm" and s["style"] == "optimizer" and problems


# ------------------------------------------------------------------------------------------------ files

def test_missing_file_is_a_normal_first_run(tmp_path):
    s, notes = st.load_state(str(tmp_path / "state.json"))
    assert s == st.default_state() and "starting fresh" in notes[0]


@pytest.mark.parametrize("content", ["", "{not json", "[1,2]", "null", '{"schema": 1, "moods": 4}', "\x00\x01"])
def test_corrupt_file_never_crashes(tmp_path, content):
    path = tmp_path / "state.json"
    path.write_text(content, encoding="utf-8")
    s, notes = st.load_state(str(path))
    assert s["schema"] == 1 and set(s["moods"]) == set(st.MOOD_KEYS)


def test_undecodable_bytes_fall_back(tmp_path):
    path = tmp_path / "state.json"
    path.write_bytes(b"\xff\xfe\x00bad")
    s, notes = st.load_state(str(path))
    assert s == st.default_state() and notes


def test_save_then_load_round_trips_and_leaves_no_temp_file(tmp_path):
    s = st.default_state(now="2026-12-23T10:00:00Z")
    st.add_memory(s, "A reading of 7 at D4.", "signal", ["sum7"], now="2026-12-23T10:00:00Z")
    path = str(tmp_path / "sub" / "state.json")
    st.save_state(path, s)
    loaded, notes = st.load_state(path)
    assert loaded == s and notes == []
    assert [p.name for p in (tmp_path / "sub").iterdir()] == ["state.json"]


def test_a_newer_schema_is_not_mangled(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"schema": 2, "moods": {"boredom": 0.9}}), encoding="utf-8")
    s, notes = st.load_state(str(path))
    assert s == st.default_state() and "newer" in notes[0]


# ------------------------------------------------------------------------------------------------ memories

def test_memories_get_ids_text_tags_and_the_mood_at_the_time():
    s = st.default_state()
    s["moods"]["curiosity"] = 0.77
    m = st.add_memory(s, "  Two   readings\nof 7.  ", "signal", ["sum7", "sum7", "x" * 99, "", "a", "b", "c", "d", "e"], now="t")
    assert m["id"] == "m0001" and m["text"] == "Two readings of 7."
    assert m["mood"]["curiosity"] == 0.77 and m["created"] == "t" and m["pinned"] is False
    assert len(m["tags"]) == st.MAX_TAGS and m["tags"][0] == "sum7" and len(m["tags"][1]) == st.MAX_TAG_LEN
    m["mood"]["curiosity"] = 0.0
    assert s["moods"]["curiosity"] == 0.77  # a snapshot, not a link
    assert st.add_memory(s, "x" * 500, "signal")["text"].__len__() == st.MAX_MEMORY_TEXT


def test_the_store_is_capped_oldest_unpinned_first():
    s = st.default_state()
    for i in range(st.MAX_MEMORIES):
        st.add_memory(s, "memory %d" % i, "signal")
    assert len(s["memories"]) == st.MAX_MEMORIES
    assert st.pin_memory(s, "m0001") and not st.pin_memory(s, "m9999")
    st.add_memory(s, "one more", "signal")
    ids = [m["id"] for m in s["memories"]]
    assert len(ids) == st.MAX_MEMORIES and "m0001" in ids and "m0002" not in ids and ids[-1] == "m%04d" % (st.MAX_MEMORIES + 1)


def test_if_everything_is_pinned_the_oldest_goes_anyway():
    s = st.default_state()
    for i in range(st.MAX_MEMORIES + 1):
        st.add_memory(s, "memory %d" % i, "signal", pinned=True)
    ids = [m["id"] for m in s["memories"]]
    assert len(ids) == st.MAX_MEMORIES and "m0001" not in ids


def test_ids_never_repeat_after_pruning_or_reload():
    s = st.default_state()
    for i in range(st.MAX_MEMORIES + 5):
        st.add_memory(s, "m", "signal")
    again, _ = st.validate_state(json.loads(json.dumps(s)))
    assert again["counters"]["memory"] == st.MAX_MEMORIES + 5
    assert st.add_memory(again, "next", "signal")["id"] == "m%04d" % (st.MAX_MEMORIES + 6)


def test_a_too_long_store_in_a_file_is_trimmed_on_load():
    s = st.default_state()
    s["memories"] = [{"id": "m%04d" % i, "text": "t", "game": "signal", "tags": [], "mood": {}, "created": None, "pinned": False}
                     for i in range(1, st.MAX_MEMORIES + 20)]
    cleaned, _ = st.validate_state(s)
    assert len(cleaned["memories"]) == st.MAX_MEMORIES and cleaned["memories"][-1]["id"] == "m%04d" % (st.MAX_MEMORIES + 19)


# ------------------------------------------------------------------------------------------------ session facts, triggers

def test_triggers_fire_on_the_touched_biases():
    s = st.default_state()
    s["biases"]["dislikes"] = [dict(WARY)]
    quiet = sig()
    assert st.detect_triggers(s["biases"], quiet) == []
    loud = sig(ping_log=[["A1", 0], ["D5", 7], ["E5", 3]], pings_vs_par=1)
    assert sorted(st.detect_triggers(s["biases"], loud)) == ["corner_a1", "row_5"]


def test_facts_name_what_happened():
    s = st.default_state()
    f = st.session_facts(sig(overlap_readings=2, par_beaten=True), s)
    assert f["surprise"] == 3 and f["new_mode"] and not f["same_mode_as_last"] and f["favourite_game"]
    s["history"]["last_mode"] = "daily_easy"
    s["history"]["recent_modes"] = ["daily_easy"]
    f = st.session_facts(sig(), s)
    assert f["same_mode_as_last"] and not f["new_mode"] and f["surprise"] == 0


# ------------------------------------------------------------------------------------------------ mood rules

BASE = styles.CHARACTERS["ohm"]["baseline_moods"]


def facts(**kw):
    base = {"game": "signal", "mode": "daily_easy", "finished": True, "won": True, "surprise": 0, "repeats": 0,
            "same_mode_as_last": False, "new_mode": False, "favourite_game": True, "over_par": 0, "triggers": []}
    base.update(kw)
    return base


def test_surprise_raises_curiosity():
    calm = {"boredom": 0.3, "curiosity": 0.5, "attachment": 0.4}
    a = st.update_moods(calm, facts(), BASE)
    b = st.update_moods(calm, facts(surprise=2), BASE)
    assert b["curiosity"] > a["curiosity"] and b["boredom"] < a["boredom"]


def test_repeats_raise_boredom():
    calm = {"boredom": 0.3, "curiosity": 0.5, "attachment": 0.4}
    a = st.update_moods(calm, facts(), BASE)
    b = st.update_moods(calm, facts(same_mode_as_last=True, repeats=2), BASE)
    assert b["boredom"] > a["boredom"] + 0.15 and b["curiosity"] < a["curiosity"]


def test_good_fit_with_the_favourite_raises_attachment_and_a_new_mode_lowers_boredom():
    calm = {"boredom": 0.3, "curiosity": 0.5, "attachment": 0.4}
    won = st.update_moods(calm, facts(), BASE)
    lost = st.update_moods(calm, facts(won=False), BASE)
    other = st.update_moods(calm, facts(favourite_game=False), BASE)
    assert won["attachment"] > lost["attachment"] and won["attachment"] > other["attachment"]
    fresh = st.update_moods(calm, facts(new_mode=True), BASE)
    assert fresh["boredom"] < won["boredom"] and fresh["curiosity"] > won["curiosity"]


def test_moods_are_clamped_and_inputs_untouched():
    hot = {"boredom": 1.0, "curiosity": 1.0, "attachment": 1.0}
    out = st.update_moods(hot, facts(same_mode_as_last=True, repeats=9, surprise=9, triggers=["a", "b", "c"]), BASE)
    assert all(0.0 <= v <= 1.0 for v in out.values()) and hot == {"boredom": 1.0, "curiosity": 1.0, "attachment": 1.0}
    cold = {"boredom": 0.0, "curiosity": 0.0, "attachment": 0.0}
    out = st.update_moods(cold, facts(won=False, new_mode=True, surprise=2), BASE)
    assert all(0.0 <= v <= 1.0 for v in out.values())


def test_moods_drift_back_toward_the_resting_point():
    far = {"boredom": 0.9, "curiosity": 0.0, "attachment": 1.0}
    out = st.update_moods(far, facts(won=False, favourite_game=False, surprise=1), BASE)
    assert out["curiosity"] > 0.0 and out["attachment"] < 1.0


def test_time_away_is_not_an_input():
    import inspect
    for fn in (st.update_moods, st.update_biases, st.apply_session, st.session_facts):
        assert not any("day" in p or "away" in p or "gap" in p for p in inspect.signature(fn).parameters)
    s = st.default_state()
    a = st.apply_session(s, sig(), "2026-01-01")
    t = st.default_state()
    b = st.apply_session(t, sig(), "2027-06-01")  # a year later: same moods
    assert s["moods"] == t["moods"] and a == b


# ------------------------------------------------------------------------------------------------ bias rules

def test_biases_move_slowly_and_in_capped_steps():
    biases = st.default_state()["biases"]
    item = biases["grudge"]
    start = item["strength"]
    assert st.shift_strength(item, 5.0) == pytest.approx(st.MAX_BIAS_STEP)
    assert st.shift_strength(item, -5.0) == pytest.approx(-st.MAX_BIAS_STEP)
    assert item["strength"] == start
    item["strength"] = 0.99
    st.shift_strength(item, 0.05)
    assert item["strength"] == 1.0


def test_each_session_changes_every_bias_by_at_most_the_step():
    s = st.default_state()
    before = json.loads(json.dumps(s["biases"]))
    st.apply_session(s, sig(won=False, ping_log=[["A1", 0], ["D5", 7]]), "2026-12-23")
    items = lambda b: [b["favourite"]] + [b["grudge"]] + b["dislikes"]  # noqa: E731
    for old, new in zip(items(before), items(s["biases"])):
        assert abs(new["strength"] - old["strength"]) <= st.MAX_BIAS_STEP + 1e-9


def play(s, rows, won):
    return st.apply_session(s, sig(won=won, ping_log=[["D%d" % r, 1] for r in rows]), "2026-12-23")


def wary(s):
    return dict((d["key"], d["strength"]) for d in s["biases"]["dislikes"])


def test_wariness_is_learned_only_from_usually_losing_there():
    s = st.default_state()
    for _ in range(12):
        play(s, [5], won=True)
    assert wary(s) == {}                                  # winning there teaches nothing
    s = st.default_state()
    for _ in range(3):
        assert play(s, [5], won=False)["learned"] == []   # too few tries to say "usually"
    assert play(s, [5], won=False)["learned"] == ["row 5"]
    assert wary(s) == {"row_5": st.MAX_BIAS_STEP}
    assert st.wary_rows(s["biases"]) == []                # not yet strong enough to keep off it
    for _ in range(3):
        play(s, [5], won=False)
    assert wary(s)["row_5"] == pytest.approx(0.2) and st.wary_rows(s["biases"]) == [5]


def test_only_the_row_it_loses_on_is_learned_and_one_at_a_time():
    s = st.default_state()
    for _ in range(6):
        play(s, [2, 3], won=True)
        play(s, [2, 7], won=False)
    assert list(wary(s)) == ["row_7"]                     # row 2 is lost only half the time


def test_wariness_fades_when_results_improve_and_is_let_go():
    s = st.default_state()
    for _ in range(6):
        play(s, [5], won=False)
    start = wary(s)["row_5"]
    dropped, previous = [], start
    for _ in range(40):
        dropped += play(s, [5], won=True)["unlearned"]
        now = wary(s).get("row_5", 0.0)
        assert previous - now <= st.MAX_BIAS_STEP + 1e-9
        previous = now
    assert dropped == ["row 5"] and wary(s) == {}


def test_an_old_built_in_dislike_is_dropped_on_load_and_learned_ones_survive(tmp_path):
    s = st.default_state()
    s["biases"]["dislikes"] = [{"key": "row_5", "label": "row 5", "strength": 0.35},
                               {"key": "reading_sum_7", "label": "readings of 7", "strength": 0.6},
                               {"key": "finish_par_plus_one", "label": "finishing one ping over par", "strength": 0.45},
                               {"key": "row_3", "label": "row 3", "strength": 0.3, "learned": True}]
    del s["history"]["recent_games"]                      # an older file has no results list
    path = tmp_path / "state.json"
    path.write_text(json.dumps(s))
    loaded, notes = st.load_state(str(path))
    assert [d["key"] for d in loaded["biases"]["dislikes"]] == ["row_3"] and loaded["history"]["recent_games"] == []
    assert not any("dislike" in n for n in notes) and not (tmp_path / "state.json.corrupt").exists()


def test_the_fake_player_keeps_off_a_row_it_is_wary_of():
    from resident.games.signal_adapter import SignalGame
    from resident.players import FakePlayer
    game = SignalGame("daily_easy", date="2026-12-23", seed=1)
    assert FakePlayer(seed=1, sloppiness=0).choose(game).endswith("5")   # the usual opening is in row 5
    game.wary_rows = (5,)
    move = FakePlayer(seed=1, sloppiness=0).choose(game)
    assert move.startswith("ping:") and not move.endswith("5")


def test_the_favourite_grows_with_wins_there():
    s = st.default_state()
    f0 = s["biases"]["favourite"]["strength"]
    st.apply_session(s, sig(), "2026-12-23")
    assert s["biases"]["favourite"]["strength"] > f0


# ------------------------------------------------------------------------------------------------ whole session

def test_apply_session_updates_history_and_the_state_file_changes():
    s = st.default_state()
    before = json.dumps(s, sort_keys=True)
    facts_out = st.apply_session(s, sig(pings_vs_par=2, moves_rejected=1), "2026-12-23", now="n1")
    assert json.dumps(s, sort_keys=True) != before
    h = s["history"]
    assert h["sessions"] == 1 and h["wins"] == 1 and h["last_mode"] == "daily_easy"
    assert h["recent_modes"] == ["daily_easy"] and h["days_played"] == {"2026-12-23": ["daily_easy"]}
    assert h["mistakes_total"] == 3  # two pings over par and one rejected pick
    assert s["counters"]["wakes"] == 1 and s["updated"] == "n1" and facts_out["over_par"] == 2
    st.apply_session(s, sig(won=False), "2026-12-23")
    assert s["history"]["losses"] == 1 and s["history"]["days_played"]["2026-12-23"] == ["daily_easy", "daily_easy"]


def test_history_is_trimmed():
    s = st.default_state()
    for day in range(1, 29):
        st.apply_session(s, sig(mode="practice"), "2026-11-%02d" % day)
    assert len(s["history"]["days_played"]) == st.MAX_DAYS_PLAYED and len(s["history"]["recent_modes"]) == st.MAX_RECENT_MODES


def test_a_whole_state_survives_a_save_load_cycle(tmp_path):
    s = st.default_state()
    for i in range(5):
        st.apply_session(s, sig(), "2026-12-%02d" % (10 + i), now="n")
        st.add_memory(s, "session %d" % i, "signal", ["x"], now="n")
    path = str(tmp_path / "state.json")
    st.save_state(path, s)
    again, notes = st.load_state(path)
    assert notes == [] and again == s
