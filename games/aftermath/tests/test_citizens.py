"""GE-9: the citizen roster."""


def _finish(game_env):
    while not game_env.module.run.is_complete():
        game_env.resolve_event()


def test_nobody_is_chosen_by_default_and_nothing_changes(game_env):
    m = game_env.module
    before = m.run.resources
    assert m.run.citizens == () and "citizens" not in m.get_state() and "citizens" not in m.meta
    _finish(game_env)
    assert m.run.resources >= 0 and all("citizens" not in e for e in m.run.event_log)
    assert "citizens" not in m.run_log_history[-1] and before == 200


def test_the_pool_takes_at_most_three_and_charges_wages(game_env):
    m = game_env.module
    assert m.run.set_citizens(["warden", "medic", "organizer", "engineer", "nobody"])
    assert m.run.citizens == ("engineer", "organizer", "medic") and m.run.resources == 170
    assert m.run.set_citizens(["gambler"]) and m.run.resources == 200 and m.run.citizen_wages == 0
    assert m.run.set_citizens([]) and m.run.citizens == () and m.run.resources == 200


def test_a_specialist_softens_only_their_own_events(game_env):
    m = game_env.module
    m.run.set_citizens(["engineer"])
    assert m.run.mitigation_for("infrastructure_failure") == 0.30
    assert m.run.mitigation_for("flood") == 0
    assert m.run.off_records


def test_the_gambler_is_deterministic(game_env):
    m = game_env.module
    m.run.set_citizens(["gambler"])
    assert m.run.growth_income_per_unit() == "10"
    for _ in range(3):
        game_env.resolve_event()
    assert [bool(e.get("citizens")) for e in m.run.event_log] == [False, False, True]
    assert m.run.event_log[2]["citizens"] == {"gambler": "lost"}
    assert "gamble fails on this event" not in game_env.elements["citizens-note"].innerText


def test_fates_are_recorded_and_a_veteran_asks_no_wage(game_env):
    m = game_env.module
    m.run.set_citizens(["engineer", "warden"])
    _finish(game_env)
    record = m.meta["citizens"]["warden"]
    assert record["runs"] == 1 and record["deeds"] + record["setbacks"] >= 1
    assert m.run_log_history[-1]["citizens"] == ["engineer", "warden"]
    m.meta["citizens"]["engineer"] = {"runs": 3, "deeds": 3, "setbacks": 0}
    m.start_new_run()
    m.run.set_citizens(["engineer"])
    assert m.run.resources == m.run.starting_resources and m.run.citizen_wages == 0


def test_citizens_save_and_load_and_old_saves_are_untouched(game_env):
    m = game_env.module
    old = m.get_state()
    m.run.set_citizens(["medic", "quartermaster"])
    saved = m.get_state()
    assert saved["citizens"] == {"ids": ["medic", "quartermaster"], "wages": 20}
    m.load_state(old)
    assert m.run.citizens == () and m.run.citizen_wages == 0
    m.load_state(saved)
    assert m.run.citizens == ("medic", "quartermaster") and m.run.resources == 180 and m.run.starting_resources == 180
    m.load_state(dict(saved, citizens={"ids": ["x", 4], "wages": -1}))
    assert m.run.citizens == ()


def test_stored_records_are_cleaned(game_env):
    from aftermath_citizens import sanitize_records

    assert sanitize_records({"medic": {"runs": 2, "deeds": -1, "setbacks": "x"}, "zed": {"runs": 1}, "warden": 5}) == {
        "medic": {"runs": 2, "deeds": 0, "setbacks": 0}}
    assert sanitize_records("nope") == {}


def test_the_controls_are_built_and_wired(game_env):
    m = game_env.module
    box = game_env.elements["citizen-organizer-toggle"]
    box.checked = True
    m.on_run_options_change()
    assert m.run.citizens == ("organizer",)
    assert "Tomas Reyes" in game_env.elements["citizens-note"].innerText
    assert "1 of 3 chosen" in game_env.elements["citizens-blurb"].innerText


def test_a_citizens_run_sets_no_record(game_env):
    m = game_env.module
    _finish(game_env)
    m.start_new_run()
    m.run.set_citizens(["engineer", "organizer", "medic"])
    for _ in range(3):
        game_env.invest_resilience()
    _finish(game_env)
    assert m.run_log_history[-1]["citizens"] == ["engineer", "organizer", "medic"]
    assert m.new_record_run_indexes() == set()
