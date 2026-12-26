"""H-5: three named chain slots inside one save, with a header switcher."""
import json

from .pagefiles import page_text


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def play(env, repairs, cycles=1):
    env.chain.funds = 5000.0
    for _ in range(repairs):
        env.invest_circularity("repair")
    for _ in range(cycles):
        env.advance_cycle()


def test_a_plain_save_has_no_slot_keys_and_the_strip_is_drawn(game_env):
    state = game_env.module.get_state()
    assert "slots" not in state and "slot_active" not in state
    for i in range(3):
        assert game_env.elements[f"slot-{i}-button"].innerText.startswith(f"{i + 1}. Chain {i + 1}")
    assert game_env.elements["slot-0-button"].attributes["aria-pressed"] == "true"
    assert "playing now" in game_env.elements["slot-0-button"].innerText
    assert "empty" in game_env.elements["slot-1-button"].innerText


def test_switching_keeps_each_chain_apart(game_env):
    m = game_env.module
    play(game_env, repairs=3, cycles=2)
    first_cycle, first_funds = game_env.chain.cycle_number, game_env.chain.funds
    click(game_env, "slot-1-button")
    assert m.active_slot == 1
    assert game_env.chain.cycle_number == 1 and game_env.chain.funds == 300.0  # a fresh chain
    assert game_env.chain.circularity_investment["repair"] == 0
    play(game_env, repairs=5, cycles=1)
    second_funds = game_env.chain.funds
    click(game_env, "slot-0-button")
    assert m.active_slot == 0
    assert (game_env.chain.cycle_number, game_env.chain.funds) == (first_cycle, first_funds)
    assert game_env.chain.circularity_investment["repair"] == 3
    click(game_env, "slot-1-button")
    assert game_env.chain.funds == second_funds and game_env.chain.circularity_investment["repair"] == 5
    assert game_env.elements["slot-1-button"].attributes["aria-pressed"] == "true"
    assert game_env.elements["slot-0-button"].attributes["aria-pressed"] == "false"


def test_the_career_and_counters_are_shared_between_slots(game_env):
    m = game_env.module
    play(game_env, repairs=1, cycles=1)
    m.career_best["clothing"] = {"best_streak": 4}
    m.chains_completed_count = 2
    click(game_env, "slot-2-button")
    assert m.career_best["clothing"] == {"best_streak": 4} and m.chains_completed_count == 2
    m.chains_completed_count = 3
    m.career_plates.add("fixer")
    click(game_env, "slot-0-button")
    assert m.chains_completed_count == 3 and "fixer" in m.career_plates  # not rolled back to the old snapshot


def test_clicking_the_active_slot_does_nothing(game_env):
    play(game_env, repairs=2, cycles=1)
    before = game_env.chain.funds
    click(game_env, "slot-0-button")
    assert game_env.chain.funds == before and game_env.module.active_slot == 0


def test_the_save_code_carries_all_slots_and_round_trips(game_env):
    m = game_env.module
    play(game_env, repairs=3, cycles=2)
    click(game_env, "slot-1-button")
    play(game_env, repairs=4, cycles=1)
    click(game_env, "slot-2-button")
    play(game_env, repairs=1, cycles=3)
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["slot_active"] == 2 and len(saved["slots"]) == 3
    assert [("state" in row) for row in saved["slots"]] == [True, True, False]  # the chain in play is the top level
    assert saved["cycle_number"] == 4
    assert all(row["pct"] >= 0 and row["played"] > 0 for row in saved["slots"])
    # a different session loads it
    game_env.reset_chain()
    m.slot_table[0]["state"] = None
    m.load_state(saved)
    assert m.active_slot == 2 and game_env.chain.cycle_number == 4
    click(game_env, "slot-0-button")
    assert game_env.chain.cycle_number == 3 and game_env.chain.circularity_investment["repair"] == 3
    click(game_env, "slot-1-button")
    assert game_env.chain.cycle_number == 2 and game_env.chain.circularity_investment["repair"] == 4
    assert m.load_report == []


def test_names_are_editable_clean_and_saved(game_env):
    m = game_env.module
    game_env.elements["slot-1-name-input"].value = "  Kitchen    goods  "
    game_env.elements["slot-1-name-input"].dispatch("change", None)
    assert m.slot_table[1]["name"] == "Kitchen goods"
    assert "2. Kitchen goods" in game_env.elements["slot-1-button"].innerText
    game_env.elements["slot-2-name-input"].value = "x" * 60
    game_env.elements["slot-2-name-input"].dispatch("change", None)
    assert len(m.slot_table[2]["name"]) == 20
    game_env.elements["slot-2-name-input"].value = "   "
    game_env.elements["slot-2-name-input"].dispatch("change", None)
    assert m.slot_table[2]["name"] == "Chain 3"
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["slots"][1]["name"] == "Kitchen goods"
    m.slot_table[1]["name"] = "lost"
    m.load_state(saved)
    assert m.slot_table[1]["name"] == "Kitchen goods"


def test_the_last_played_time_reads_naturally(game_env, monkeypatch):
    m = game_env.module
    play(game_env, repairs=1, cycles=1)
    monkeypatch.setattr(m, "slot_now", lambda: 1_000_000)
    click(game_env, "slot-1-button")
    monkeypatch.setattr(m, "slot_now", lambda: 1_000_000 + 7200)
    m.render()
    assert "played 2 h ago" in game_env.elements["slot-0-button"].innerText
    monkeypatch.setattr(m, "slot_now", lambda: 1_000_000 + 30)
    m.render()
    assert "just now" in game_env.elements["slot-0-button"].innerText
    assert [m.ago_text(s) for s in (59, 60, 3599, 3600, 86399, 86400, 172800)] == [
        "just now", "1 min ago", "59 min ago", "1 h ago", "23 h ago", "1 day ago", "2 days ago"]


def test_the_percent_on_a_waiting_slot_is_its_own(game_env):
    m = game_env.module
    play(game_env, repairs=10, cycles=1)  # 10 repair = 30 of 50 units
    live = round(game_env.chain.circular_fraction_this_cycle() * 100)
    assert live == 60
    click(game_env, "slot-1-button")
    assert m.slot_table[0]["pct"] == 60
    assert "60% circular" in game_env.elements["slot-0-button"].innerText
    assert "0% circular, playing now" in game_env.elements["slot-1-button"].innerText


def test_an_old_save_loads_as_one_chain_with_default_names(game_env):
    m = game_env.module
    play(game_env, repairs=2, cycles=1)
    click(game_env, "slot-1-button")
    legacy = json.loads(json.dumps(m.get_state()))
    del legacy["slots"], legacy["slot_active"]
    m.load_state(legacy)
    assert m.active_slot == 0 and [e["name"] for e in m.slot_table] == ["Chain 1", "Chain 2", "Chain 3"]
    assert all(e["state"] is None for e in m.slot_table) and m.load_report == []


def test_damaged_slot_data_is_repaired_not_fatal(game_env):
    m = game_env.module
    play(game_env, repairs=2, cycles=1)
    click(game_env, "slot-1-button")
    saved = json.loads(json.dumps(m.get_state()))
    broken = json.loads(json.dumps(saved))
    broken["slots"][0]["state"] = {"cycle_number": "three"}
    m.load_state(broken)
    assert m.slot_table[0]["state"] is None and ("Chain 1 (slot 1)", "reset") in m.load_report
    assert game_env.chain.cycle_number == saved["cycle_number"]
    for bad_rows in ("yes", [None], [{}, {}]):
        broken = dict(saved, slots=bad_rows)
        m.load_state(broken)
        assert m.active_slot == 0 and all(e["state"] is None for e in m.slot_table)
        assert ("Chain slots", "reset") in m.load_report
    broken = dict(saved, slot_active=9)
    m.load_state(broken)
    assert m.active_slot == 0 and ("Active chain slot", "repaired") in m.load_report
    broken = json.loads(json.dumps(saved))
    broken["slots"][2] = "junk"
    broken["slots"][0]["pct"], broken["slots"][0]["played"], broken["slots"][0]["name"] = "x", -5, 7
    m.load_state(broken)
    assert m.slot_table[0]["pct"] == 0 and m.slot_table[0]["played"] == 0 and m.slot_table[0]["name"] == "Chain 1"
    assert m.slot_table[2]["state"] is None


def test_an_empty_slot_starts_a_new_chain_and_keeps_the_ones_before(game_env):
    m = game_env.module
    play(game_env, repairs=2, cycles=1)
    click(game_env, "slot-2-button")
    assert m.slot_table[0]["state"] is not None
    assert game_env.chain.total_produced == 0
    # the new chain may use the pre-game options again
    click(game_env, "chain-size-long-button")
    assert game_env.chain.size == "long"
    click(game_env, "slot-0-button")
    assert game_env.chain.size == "standard" and game_env.chain.cycle_number == 2


def test_the_markup_has_the_strip_and_the_desktop_zone():
    html = page_text()
    assert 'id="slot-switcher"' in html and "loop_slots.py" in html and "loop_slotactions.py" in html
    config = json.loads(open(__import__("pathlib").Path(__file__).resolve().parent.parent / "pc-config.json", encoding="utf-8").read())
    assert "#slot-switcher" in config["zones"]["topbar"]


def test_the_other_slots_look_switched_off_while_a_puzzle_is_played(game_env):
    """QA-2: the buttons used to stay live in a puzzle and do nothing when pressed."""
    game = game_env.module
    slots = lambda: [game_env.elements[f"slot-{i}-button"].disabled for i in range(3)]
    game.on_puzzle_start("factory_floor")
    assert slots() == [False, True, True]
    game.on_puzzle_leave()
    assert slots() == [False, False, False]
