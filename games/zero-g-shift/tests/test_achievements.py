"""Milestone 6: the fourteen achievements. Everything is computed from the cleared bays and four small facts, written to the save and never read back, and
every one can be earned on every difficulty by playing through the real engine actions."""

import json
import re
from pathlib import Path

import pytest

import achievements
import bays
import game
import rules
import solver

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
KIT = (GAME_DIR / "app-4-kit.js").read_text(encoding="utf-8")
BY_ID = {a[0]: a for a in achievements.ACHIEVEMENTS}


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def setup_function(_fn):
    game.game.__init__()
    game.difficulty = "normal"


def teardown_function(_fn):
    game.difficulty = "normal"


def earned_ids(v):
    return [a["id"] for a in v["achievements"] if a["earned"]]


def play(bay_id, line):
    """Go to the bay, start it afresh (a bay played before keeps its moves) and thrust the line."""
    if call(action="pick", bay=bay_id)["bay"]["moves"]:
        call(action="restart")
    for d in line:
        v = call(action="thrust", d=d)
        assert v["ok"], (bay_id, v["message"])
    return v


def play_stored(bay):
    return play(bay.id, bay.line)


def path_to(bay, wanted):
    """A shortest line of moves from the bay's start to the first position (or move) that `wanted(analysis, index, move info)` likes."""
    a = solver.analysis(bay)
    parent = {0: None}
    queue = [0]
    for i in queue:
        for d, j in zip(solver.ORDER, a.edges[i]):
            if j < 0:
                continue
            if wanted(a, i, d):
                line = [d]
                k = i
                while parent[k]:
                    k, e = parent[k]
                    line.append(e)
                return "".join(reversed(line))
            if j not in parent:
                parent[j] = (i, d)
                queue.append(j)
    return None


# ---- the catalogue -------------------------------------------------------------------------------------------------------------
def test_manifest_matches_the_engine_table_and_has_fourteen():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [m["id"] for m in manifest] == list(achievements.IDS) and len(manifest) == 14
    for entry, row in zip(manifest, achievements.ACHIEVEMENTS):
        assert entry == {"id": row[0], "label": row[1], "description": row[2]}
    assert len(set(achievements.IDS)) == 14 and all(re.fullmatch(r"[a-z_]+", i) for i in achievements.IDS)


def test_the_plans_fourteen_names_are_all_there():
    assert {a[1] for a in achievements.ACHIEVEMENTS} == {
        "First Delivery", "Ten Bays", "Twenty-Four Bays", "All Forty-Eight", "Deck Done", "Four Decks", "At Par", "Par Hand", "Perfect Hold",
        "Long Slide", "Doorkeeper", "Hatch Runner", "Back Out", "Nothing Wasted"}


def test_every_achievement_has_a_visible_number_and_none_is_hidden():
    for a in achievements.view({}):
        assert a["need"] >= 1 and a["have"] == 0 and not a["earned"] and a["label"] and a["description"]
    assert "hidden" not in (GAME_DIR / "achievements.json").read_text(encoding="utf-8")


def test_totals_follow_the_game_size_and_nothing_is_time_luck_or_streak_based():
    assert BY_ID["all_forty_eight"][4] == len(bays.ALL_BAYS) == 48 and BY_ID["four_decks"][4] <= len(bays.DECK_LIST)
    allowed = {"cleared", "decks", "par", "perfect", "long", "doors", "hatch", "back_out", "pure"}
    for _i, label, description, fact, _n in achievements.ACHIEVEMENTS:
        for word in ("day", "week", "streak", "daily", "minute", "second", "random", "luck", "timed", "hurry"):
            assert word not in description.lower().split(), (label, word)
        assert fact in allowed


def test_the_engine_module_reads_no_clock_and_is_in_the_page_module_list():
    text = (GAME_DIR / "achievements.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(time|datetime|random|secrets)\b", text, flags=re.M)
    assert '"achievements.py"' in (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")


# ---- each rule needs what it says and not less ---------------------------------------------------------------------------------
def test_a_fresh_game_has_nothing_earned_and_says_so_in_words():
    v = call(action="open")
    assert earned_ids(v) == [] and v["achievements_summary"] == {"earned": 0, "total": 14, "text": "0 of 14 achievements earned"} and len(v["achievements"]) == 14


def test_the_counts_need_exactly_their_number():
    cleared = {b.id: b.par for b in bays.ALL_BAYS}
    ids = bays.ORDER

    def have(n, pure=()):
        return achievements.earned(achievements.facts({i: cleared[i] for i in ids[:n]}, {}, set(pure)))
    assert have(0) == [] and have(1) == ["first_delivery"]
    assert "ten_bays" not in have(9) and "ten_bays" in have(10)
    assert "twenty_four_bays" not in have(23) and "twenty_four_bays" in have(24)
    assert "all_forty_eight" not in have(47) and "all_forty_eight" in have(48)
    assert "deck_done" not in have(7) and "deck_done" in have(8) and "four_decks" not in have(31) and "four_decks" in have(32)
    assert "at_par" not in have(4) and "at_par" in have(5) and "par_hand" not in have(19) and "par_hand" in have(20)
    assert "perfect_hold" not in have(7) and "perfect_hold" in have(8) and "nothing_wasted" in have(1, pure=["first-pallet"])


def test_a_slow_clear_counts_as_a_bay_but_not_as_a_par_medal():
    facts = achievements.facts({"first-pallet": 7}, {}, set())
    assert facts["cleared"] == 1 and facts["par"] == 0 and facts["perfect"] == 0 and facts["decks"] == 0


def test_the_small_facts_each_need_their_threshold():
    base = achievements.earned(achievements.facts({}, {"long": 7}, set()))
    assert base == [] and achievements.earned(achievements.facts({}, {"long": 8}, set())) == ["long_slide"]
    assert achievements.earned(achievements.facts({}, {"hatch": 1}, set())) == ["hatch_runner"]
    assert achievements.earned(achievements.facts({}, {"back_out": 1}, set())) == ["back_out"]


def test_doorkeeper_needs_a_cleared_bay_that_has_a_door():
    door_bay = next(b for b in bays.ALL_BAYS if b.door)
    plain = next(b for b in bays.ALL_BAYS if not b.door)
    assert "doorkeeper" not in achievements.earned(achievements.facts({plain.id: plain.par}, {}, set()))
    assert "doorkeeper" in achievements.earned(achievements.facts({door_bay.id: door_bay.par}, {}, set()))


# ---- reachable through the real actions, on every difficulty --------------------------------------------------------------------
@pytest.mark.parametrize("level", ["easy", "normal", "hard"])
def test_all_fourteen_are_earned_by_playing_through_the_real_actions(level):
    call(action="difficulty", level=level)
    for b in bays.ALL_BAYS:
        play_stored(b)
    long_bay = next(b for b in bays.ALL_BAYS if solver.analysis(b).longest_slide_available() >= 8)
    play(long_bay.id, path_to(long_bay, lambda a, i, d: rules.step(long_bay, a.states[i], d)[1]["longest"] >= 8))
    dead_bay = bays.BY_ID["matched-pair"]
    line = path_to(dead_bay, lambda a, i, d: a.dist[a.edges[i][solver.ORDER.index(d)]] < 0)
    assert line is not None
    play(dead_bay.id, line)
    call(action="back")
    v = call(action="open")
    assert earned_ids(v) == list(achievements.IDS) and v["achievements_summary"]["text"] == "14 of 14 achievements earned"


def test_hatch_runner_comes_from_a_real_crate_slide_through_a_hatch_and_not_from_anything_else():
    b = bays.BY_ID["service-hatch"]
    assert call(action="open")["achievements"][11]["earned"] is False
    line = path_to(b, lambda a, i, d: rules.step(b, a.states[i], d)[1]["hatch"])
    assert line is not None
    play(b.id, line)
    assert game.game.facts["hatch"] == 1 and "hatch_runner" in earned_ids(call(action="open"))


def test_long_slide_needs_a_slide_of_eight_cells_and_seven_is_not_enough():
    b = bays.BY_ID["first-pallet"]
    play(b.id, "D")
    assert game.game.facts["long"] < 8 and "long_slide" not in earned_ids(call(action="open"))


def test_back_out_only_counts_a_step_back_from_a_dead_end():
    b = bays.BY_ID["matched-pair"]
    play(b.id, b.line[:2])
    call(action="back")
    assert game.game.facts["back_out"] == 0 and "back_out" not in earned_ids(call(action="open"))


def test_nothing_wasted_needs_exactly_par_and_no_hint():
    b = bays.BY_ID["dock-lane"]
    call(action="pick", bay=b.id)
    call(action="hint")
    play(b.id, b.line)
    assert "nothing_wasted" not in earned_ids(call(action="open"))
    call(action="pick", bay="first-pallet")
    play("first-pallet", bays.BY_ID["first-pallet"].line)
    assert "nothing_wasted" in earned_ids(call(action="open")) and game.game.pure == {"first-pallet"}


def test_an_earned_achievement_is_saved_for_the_hub_but_never_read_back_and_states_only_go_up():
    play_stored(bays.BY_ID["first-pallet"])
    state = json.loads(json.dumps(game.get_state()))
    assert state["achievements_earned"] == ["first_delivery", "nothing_wasted"]
    game.game.__init__()
    state["achievements_earned"] = list(achievements.IDS)                     # a hand-edited save cannot claim them
    game.load_state(state)
    assert earned_ids(call(action="open")) == ["first_delivery", "nothing_wasted"]
    call(action="restart")
    call(action="back")
    assert "first_delivery" in earned_ids(call(action="open"))


def test_a_fresh_game_still_saves_as_nothing_and_loading_a_save_does_not_toast():
    assert game.get_state() == {}
    assert "A.knownEarned = null" in (GAME_DIR / "app.js").read_text(encoding="utf-8")


def test_the_page_has_the_panel_the_toast_the_share_button_and_the_count_on_the_button():
    for needle in ('id="achievements-panel"', 'id="achievements-list"', 'id="achievements-count"', 'id="achievements-toggle-button"', "shared/achievement-share.js"):
        assert needle in HTML
    for needle in ("data-achievement-id", "data-achievement-label", "Achievement unlocked: ", "knownEarned !== null", "Achievements (", "achievements_summary.text"):
        assert needle in KIT
