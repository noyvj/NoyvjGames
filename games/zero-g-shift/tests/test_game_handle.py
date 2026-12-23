"""The engine entry point: every action, the whole view, refusals and the free tools (step back, restart, Can I still win?)."""

import json

import pytest

import bays
import game
import progress
import rules


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


@pytest.fixture(autouse=True)
def fresh():
    game.game.__init__()


def play(line, bay_id=None):
    if bay_id:
        call(action="pick", bay=bay_id)
    out = None
    for d in line:
        out = call(action="thrust", d=d)
        assert out["ok"], out["message"]
    return out


def test_the_view_has_exactly_these_keys_and_a_fresh_bay():
    v = call(action="open")
    assert set(v) == {"ok", "message", "bay", "verdict", "move", "decks", "manifest", "totals", "tally", "goals", "goals_summary", "info", "difficulty", "achievements", "achievements_summary"}
    b = v["bay"]
    assert b["id"] == "first-pallet" and b["par"] == 4 and b["moves"] == 0 and b["status"] == "open" and b["best"] is None
    assert b["can_back"] is False and b["can_restart"] is False and b["svg"].startswith("<svg") and b["words"][0].startswith("You are at")
    assert v["totals"] == {"bays": len(bays.ALL_BAYS), "cleared": 0, "par": 0, "decks": len(bays.DECK_LIST), "decks_done": 0}
    assert v["tally"] == {"moves": 0, "back": 0, "restarts": 0, "hints": 0, "checks": 0}


def test_an_unknown_action_and_a_bad_request_are_refused_without_touching_the_game():
    assert call(action="dance")["error"].startswith("unknown action")
    assert json.loads(game.handle("not json"))["error"] == "bad request"
    assert call(action="open")["bay"]["moves"] == 0


def test_a_thrust_moves_you_and_counts_one_move():
    v = call(action="thrust", d="D")
    assert v["ok"] and v["bay"]["moves"] == 1 and v["tally"]["moves"] == 1 and v["move"]["d"] == "D"
    assert v["move"]["push"] is not None                           # the first move of bay 1 pushes the crate down
    assert v["bay"]["line"] == "D" and v["bay"]["can_back"] and v["bay"]["can_restart"]


def test_a_thrust_that_changes_nothing_or_names_no_direction_is_refused_and_not_counted():
    n = 0
    while call(action="thrust", d="D")["ok"]:                       # slide down until the wall stops every further thrust that way
        n += 1
    v = call(action="thrust", d="D")
    assert v["ok"] is False and "Nothing happens" in v["message"] and v["tally"]["moves"] == n
    for bad in ("X", "", None, 5, ["U"]):
        assert call(action="thrust", d=bad)["ok"] is False
    assert call(action="open")["bay"]["moves"] == n


def test_playing_the_stored_line_clears_the_bay_at_par_and_records_it():
    b = bays.BY_ID["first-pallet"]
    v = play(b.line)
    assert v["verdict"]["kind"] == "cleared" and v["verdict"]["moves"] == 4 and v["verdict"]["medal"] == "par"
    assert v["bay"]["clear_now"] and v["bay"]["status"] == "cleared" and v["bay"]["best"] == 4 and v["bay"]["medal"] == "par"
    assert v["totals"]["cleared"] == 1 and v["totals"]["par"] == 1 and v["decks"][0]["bays"][0]["medal"] == "par"
    assert "Bay clear in 4 moves" in v["message"]


def test_a_clear_bay_takes_no_more_thrusts_until_you_step_back_or_restart():
    play(bays.BY_ID["first-pallet"].line)
    v = call(action="thrust", d="U")
    assert v["ok"] is False and "This bay is clear" in v["message"] and v["bay"]["moves"] == 4


def test_a_slower_clear_keeps_the_best_and_a_faster_one_replaces_it():
    b = bays.BY_ID["dock-lane"]
    import solver
    a = solver.analysis(b)
    parent = {0: None}
    depth = {0: 0}
    queue = [0]
    for i in queue:
        for d, j in zip(solver.ORDER, a.edges[i]):
            if j >= 0 and j not in parent:
                parent[j] = (i, d)
                depth[j] = depth[i] + 1
                queue.append(j)
    detour = min((i for i in parent if a.dist[i] >= 0 and depth[i] + a.dist[i] > b.par), key=lambda i: (depth[i] + a.dist[i], i))
    line = parent_path(parent, detour) + a.line_from(a.states[detour])
    assert len(line) > b.par
    v = play(line, "dock-lane")
    assert v["verdict"]["kind"] == "cleared" and v["bay"]["best"] == len(line) and v["verdict"]["medal"] in ("close", "done")
    call(action="restart")
    v = play(b.line)
    assert v["verdict"]["kind"] == "improved" and v["bay"]["best"] == b.par and v["verdict"]["previous"] == len(line)
    call(action="restart")
    v = play(line)
    assert v["verdict"]["kind"] == "again" and v["bay"]["best"] == b.par and v["verdict"]["moves"] == len(line)


def test_step_back_undoes_one_move_and_is_free_and_counted():
    play("DR")
    v = call(action="back")
    assert v["ok"] and v["bay"]["line"] == "D" and v["tally"]["back"] == 1 and "Stepped back" in v["message"]
    call(action="back")
    v = call(action="back")
    assert v["ok"] is False and "nothing to step back" in v["message"] and v["tally"]["back"] == 2


def test_restart_sets_the_attempt_aside_and_step_back_straight_after_brings_it_back():
    play("DRD")
    v = call(action="restart")
    assert v["bay"]["moves"] == 0 and v["tally"]["restarts"] == 1 and v["bay"]["undo_restart"] and v["bay"]["can_back"]
    v = call(action="back")
    assert v["bay"]["line"] == "DRD" and "set-aside attempt is back" in v["message"] and v["bay"]["undo_restart"] is False
    assert call(action="restart")["ok"] and call(action="restart")["ok"] is False        # restarting an untouched bay is refused


def test_a_new_thrust_after_a_restart_forgets_the_set_aside_attempt():
    play("DR")
    call(action="restart")
    play("D")
    v = call(action="restart")
    v = call(action="back")                                         # brings back the NEWER attempt only
    assert v["bay"]["line"] == "D"


def test_every_bay_is_open_from_the_start_and_next_skips_cleared_bays():
    for bid in bays.ORDER:
        assert call(action="pick", bay=bid)["bay"]["id"] == bid
    call(action="pick", bay="first-pallet")
    assert call(action="next")["bay"]["id"] == "dock-lane"
    assert call(action="pick", bay="nope")["ok"] is False
    assert call(action="pick", bay=7)["ok"] is False


def test_can_i_still_win_says_yes_in_a_good_position_and_never_changes_it():
    play("D")
    before = call(action="open")["bay"]
    v = call(action="check")
    assert v["ok"] and v["message"].startswith("Yes") and v["tally"]["checks"] == 1
    assert v["bay"]["line"] == before["line"] and v["bay"]["svg"] == before["svg"]


def test_can_i_still_win_names_the_move_that_broke_the_bay_and_leaves_the_position_alone():
    import solver
    b = None
    line = None
    for bay in bays.ALL_BAYS:                                      # the first authored bay that has a dead position and a way to reach one
        a = solver.analysis(bay)
        if a.dead_count():
            parent = {0: None}
            queue = [0]
            for i in queue:
                for d, j in zip(solver.ORDER, a.edges[i]):
                    if j >= 0 and j not in parent:
                        parent[j] = (i, d)
                        queue.append(j)
            dead = min((i for i in range(len(a.states)) if a.dist[i] < 0 and i in parent), key=lambda i: len(parent_path(parent, i)), default=None)
            if dead is not None:
                b, line = bay, parent_path(parent, dead)
                break
    assert b is not None, "some bay has a position that can no longer be cleared"
    play(line, b.id)
    v = call(action="check")
    k = solver.first_broken_move(b, line)
    assert v["message"].startswith("No: move %d (%s)" % (k, rules.DIR_NAMES[line[k - 1]])) and v["bay"]["line"] == line and v["bay"]["moves"] == len(line)
    assert "Step back %d time" % (len(line) - k + 1) in v["message"]


def parent_path(parent, i):
    out = []
    while parent[i]:
        i, d = parent[i]
        out.append(d)
    return "".join(reversed(out))


def test_step_back_after_a_dead_end_is_remembered_as_a_fact():
    import solver
    for bay in bays.ALL_BAYS:
        a = solver.analysis(bay)
        dead = [i for i in range(len(a.states)) if a.dist[i] < 0]
        if dead:
            parent = {0: None}
            queue = [0]
            for i in queue:
                for d, j in zip(solver.ORDER, a.edges[i]):
                    if j >= 0 and j not in parent:
                        parent[j] = (i, d)
                        queue.append(j)
            reachable = [i for i in dead if i in parent]
            if reachable:
                play(parent_path(parent, reachable[0]), bay.id)
                assert game.game.facts["back_out"] == 0
                call(action="back")
                assert game.game.facts["back_out"] == 1
                return
    pytest.fail("no bay has a dead position")


def test_reset_starts_over_and_picking_is_not_counted():
    play(bays.BY_ID["first-pallet"].line)
    v = call(action="reset")
    assert v["totals"]["cleared"] == 0 and v["tally"]["moves"] == 0 and v["bay"]["moves"] == 0 and game.get_state() == {}
    assert call(action="pick", bay="dock-lane")["tally"]["moves"] == 0


def test_every_action_moves_a_visible_number():
    base = call(action="open")["tally"]
    assert call(action="thrust", d="D")["tally"]["moves"] == base["moves"] + 1
    assert call(action="back")["tally"]["back"] == base["back"] + 1
    play("D")
    assert call(action="restart")["tally"]["restarts"] == base["restarts"] + 1
    assert call(action="check")["tally"]["checks"] == base["checks"] + 1


def test_medals_are_read_from_par():
    b = bays.BY_ID["dock-lane"]
    assert progress.medal(b, b.par) == "par" and progress.medal(b, b.par + 1) == "close" and progress.medal(b, b.par + 3) == "close"
    assert progress.medal(b, b.par + 4) == "done" and progress.medal(b, None) is None
