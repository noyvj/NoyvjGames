"""GE-30: named legacy monuments for top-three runs (art icons, plaques, a trophy shelf, kept in meta)."""


def _finish(game_env, resources, run_number=None, **options):
    """Plays a fresh run to the end with `resources` in hand at the start (so its score is about that)."""
    m = game_env.module
    m.run = m.RunState(run_number=run_number or m.runstate.highest_awarded_run + 1)
    for key, value in options.items():
        setattr(m.run, key, value)
    m.run.resources = resources
    m.runstate.highest_awarded_run = m.run.run_number - 1
    for _ in range(7):
        m.run.resolve_next_event()
    return m.run


def _seed_history(game_env, scores):
    m = game_env.module
    m.runstate.run_history[:] = list(scores)
    m.runstate.meta["settlement_name"] = "Saltmarsh"


def test_a_top_three_run_with_enough_history_adds_a_monument(game_env):
    m = game_env.module
    _seed_history(game_env, [50, 80, 120])
    run = _finish(game_env, 2000)
    found = m.monuments()
    assert len(found) == 1 and found[0] == {"run": run.run_number, "score": int(round(run.run_score())), "rank": 1, "name": "Saltmarsh"}
    assert len(m.runstate.run_history) == 4


def test_the_rank_is_the_place_among_earlier_scores(game_env):
    m = game_env.module
    assert m.score_rank(100, [50, 200, 300]) == 3
    assert m.score_rank(250, [50, 200, 300]) == 2
    assert m.score_rank(300, [50, 200, 300]) == 1  # a tie shares the better place
    _seed_history(game_env, [9000, 8000, 7000, 10])
    _finish(game_env, 2000)  # beats only one: fourth place, no monument
    assert m.monuments() == []
    _seed_history(game_env, [9000, 10, 20, 30])
    run = _finish(game_env, 2000)
    assert m.monuments()[-1]["rank"] == 2 and run.run_score() < 9000


def test_too_little_history_or_a_low_score_earns_nothing(game_env):
    m = game_env.module
    _seed_history(game_env, [50, 80])
    _finish(game_env, 2000)
    assert m.monuments() == []  # only three runs in all: a "top 3" would be automatic
    _seed_history(game_env, [3000, 3000, 3000, 3000, 3000])
    _finish(game_env, 100)
    assert m.monuments() == []


def test_neighbour_aid_and_hand_built_schedules_never_earn_one(game_env):
    m = game_env.module
    _seed_history(game_env, [50, 80, 120])
    m.run = m.RunState(run_number=1, custom_events=["flood", "storm", "heatwave"], custom_name="Mine")
    m.run.resources = 2000
    for _ in range(3):
        m.run.resolve_next_event()
    assert m.monuments() == []
    _seed_history(game_env, [50, 80, 120])
    m.run = m.RunState(run_number=1)
    m.run.resources = 2000
    m.run.event_log.append({"type": "flood", "damage": 1.0, "severity": 1.0, "aid": 10.0})
    m.run.event_index = 1
    for _ in range(6):
        m.run.resolve_next_event()
    assert m.run.aid_given == 10.0 and m.monuments() == []


def test_a_run_pays_out_once_so_it_adds_one_monument_even_if_a_stale_save_replays_it(game_env):
    m = game_env.module
    _seed_history(game_env, [50, 80, 120])
    run = _finish(game_env, 2000)
    assert len(m.monuments()) == 1
    stale = m.RunState(run_number=run.run_number)
    stale.resources = 2000
    for _ in range(7):
        stale.resolve_next_event()  # run_number is already awarded: no payout, so no second monument
    assert len(m.monuments()) == 1


def test_monuments_are_kept_oldest_first_and_capped(game_env):
    m = game_env.module
    _seed_history(game_env, [5, 6, 7])
    m.runstate.meta["monuments"] = [{"run": n, "score": n, "rank": 3, "name": "A"} for n in range(1, 31)]
    _finish(game_env, 2000, run_number=99)
    kept = m.monuments()
    assert len(kept) == 30 and kept[-1]["run"] == 99 and kept[0]["run"] == 2


def test_the_art_shows_the_newest_icons_with_plaques_and_the_shelf_lists_them_all(game_env):
    m = game_env.module
    m.runstate.meta["monuments"] = [
        {"run": n, "score": 100 + n, "rank": 1 + n % 3, "name": "Saltmarsh"} for n in range(1, 9)
    ]
    m.render()
    row = game_env.elements["settlement-monuments"]
    assert row.getAttribute("aria-hidden") == "true" and len(row.children) == 6
    assert [c.title for c in row.children][-1] == "“Saltmarsh”: run 8, score 108, your third best run at the time"
    shelf = game_env.elements["trophy-shelf"]
    assert shelf.hidden is False and len(shelf.children) == 9  # heading + 8 lines
    assert shelf.children[0].innerText == "Trophy shelf (8 monuments, kept for good)"
    assert shelf.children[1].innerText.startswith("\u26F2 “Saltmarsh”: run 8")  # newest first (run 8 is a third-place fountain)


def test_with_no_monuments_the_shelf_is_hidden_and_the_art_row_empty(game_env):
    m = game_env.module
    m.render()
    assert game_env.elements["trophy-shelf"].hidden is True
    assert game_env.elements["settlement-monuments"].children == []


def test_monuments_survive_a_reload_and_the_progress_export(game_env):
    m = game_env.module
    _seed_history(game_env, [50, 80, 120])
    _finish(game_env, 2000)
    saved = m.load_meta()
    assert saved["monuments"] == m.monuments()
    code = game_env.export_progress()
    m.runstate.meta["monuments"] = []
    game_env.import_progress(code)
    assert len(m.monuments()) == 1 and m.monuments()[0]["name"] == "Saltmarsh"


def test_a_plain_meta_has_no_monuments_key_and_bad_stored_monuments_are_dropped(game_env):
    m = game_env.module
    assert "monuments" not in m._default_meta() and "monuments" not in m._sanitize_meta({})
    messy = [
        {"run": 3, "score": 90, "rank": 2, "name": "Ok"}, {"run": 0, "score": 1, "rank": 1, "name": "x"},
        {"run": 4, "score": 1, "rank": 7, "name": "x"}, {"run": 5, "score": True, "rank": 1, "name": "x"},
        {"run": 6, "score": 5, "rank": 1, "name": 9}, "junk", None, {"run": 7, "score": 5, "rank": 3, "name": "  "},
    ]
    cleaned = m._sanitize_meta({"monuments": messy})["monuments"]
    assert cleaned == [{"run": 3, "score": 90, "rank": 2, "name": "Ok"}, {"run": 7, "score": 5, "rank": 3, "name": "Unnamed settlement"}]
    assert "monuments" not in m._sanitize_meta({"monuments": "nope"})
