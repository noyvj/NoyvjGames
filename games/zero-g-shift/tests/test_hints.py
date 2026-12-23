"""The hint ladder: three free rungs that only open when asked, worked out from the current position, and the difficulty levels."""

import json

import pytest

import bays
import game
import hints
import rules
import solver


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


@pytest.fixture(autouse=True)
def fresh():
    game.game.__init__()
    game.difficulty = "normal"
    yield
    game.difficulty = "normal"


def test_nothing_is_shown_until_the_player_presses_and_the_first_button_asks():
    v = call(action="open")
    h = v["bay"]["hint"]
    assert h["rung"] == 0 and h["nudge"] == "" and h["hint"] == "" and not h["answer"] and h["can_ask"] and h["ghost"] is None
    assert "zg-ghost" not in v["bay"]["svg"]
    assert "Would you like a suggestion?" in open(game.__file__.replace("game.py", "index.html"), encoding="utf-8").read()


def test_each_press_opens_one_rung_and_counts_one_hint_and_changes_no_record():
    for rung, key in ((1, "nudge"), (2, "hint"), (3, "answer")):
        v = call(action="hint")
        assert v["ok"] and v["bay"]["hint"]["rung"] == rung and v["bay"]["hint"][key] and v["tally"]["hints"] == rung
    assert call(action="open")["totals"]["cleared"] == 0 and call(action="hint")["ok"] is False
    assert call(action="open")["tally"]["hints"] == 3 and game.game.rungs == {"first-pallet": 3}


def test_the_nudge_names_the_first_crate_and_an_area_but_never_a_cell():
    b = bays.BY_ID["matched-pair"]
    call(action="pick", bay=b.id)
    text = call(action="hint")["bay"]["hint"]["nudge"]
    assert text.startswith("Look at the circle crate A, ") and "column" not in text and "row" not in text
    assert text.endswith("sends gliding.")


def test_the_hint_is_the_first_move_of_a_shortest_way_from_here_drawn_as_an_arrow():
    b = bays.BY_ID["dock-lane"]
    call(action="pick", bay=b.id)
    call(action="hint")
    v = call(action="hint")
    assert v["bay"]["hint"]["hint"] == "Try this: thrust %s. It is drawn as an arrow on you." % rules.DIR_NAMES[b.line[0]]
    assert v["bay"]["hint"]["ghost"] == {"first": b.line[0], "path": []} and "zg-ghost-arrow" in v["bay"]["svg"] and "zg-ghost-path" not in v["bay"]["svg"]


def test_the_answer_lists_every_move_in_words_and_draws_the_path_with_numbered_stops():
    b = bays.BY_ID["dock-lane"]
    call(action="pick", bay=b.id)
    for _ in range(3):
        v = call(action="hint")
    h = v["bay"]["hint"]
    assert h["answer"] and len(h["answer_lines"]) == b.par and h["answer_lines"][0].startswith("Thrust %s." % rules.DIR_NAMES[b.line[0]])
    assert len(h["ghost"]["path"]) == b.par + 1 and v["bay"]["svg"].count("zg-ghost-dot") == b.par


def test_hints_follow_the_position_you_are_in_not_the_start():
    b = bays.BY_ID["dock-lane"]
    call(action="pick", bay=b.id)
    for _ in range(3):
        call(action="hint")
    for d in b.line[:2]:
        v = call(action="thrust", d=d)
    h = v["bay"]["hint"]
    assert len(h["answer_lines"]) == b.par - 2 and h["ghost"]["first"] == b.line[2]


def test_in_a_position_that_cannot_be_cleared_the_ladder_says_so_and_offers_no_path():
    for bay in bays.ALL_BAYS:
        a = solver.analysis(bay)
        dead = [i for i in range(len(a.states)) if a.dist[i] < 0]
        if not dead:
            continue
        parent = {0: None}
        queue = [0]
        for i in queue:
            for d, j in zip(solver.ORDER, a.edges[i]):
                if j >= 0 and j not in parent:
                    parent[j] = (i, d)
                    queue.append(j)
        target = next(i for i in dead if i in parent)
        line = []
        while parent[target]:
            target, d = parent[target]
            line.append(d)
        call(action="pick", bay=bay.id)
        for d in reversed(line):
            call(action="thrust", d=d)
        for _ in range(3):
            v = call(action="hint")
        h = v["bay"]["hint"]
        assert h["dead"] and "no longer be cleared" in h["nudge"] and h["ghost"] is None and h["answer_lines"] == [] and not h["answer"]
        assert call(action="play_answer")["ok"] is False
        return
    pytest.fail("no dead position")


def test_play_it_plays_the_shortest_way_as_real_counted_moves_and_clears_the_bay_at_par():
    b = bays.BY_ID["dock-lane"]
    call(action="pick", bay=b.id)
    assert call(action="play_answer")["ok"] is False                    # the answer rung is not open yet
    for _ in range(3):
        call(action="hint")
    v = call(action="play_answer")
    assert v["ok"] and v["verdict"]["kind"] == "cleared" and v["verdict"]["medal"] == "par" and v["tally"]["moves"] == b.par
    assert game.game.pure == set(), "a bay cleared with the answer is not Nothing Wasted"


def test_a_hint_on_a_clear_bay_is_refused():
    for d in bays.BY_ID["first-pallet"].line:
        call(action="thrust", d=d)
    v = call(action="hint")
    assert v["ok"] is False and "nothing left to hint at" in v["message"] and v["tally"]["hints"] == 0


def test_easy_opens_the_nudge_and_the_hint_together_on_the_first_press():
    assert call(action="difficulty", level="easy")["difficulty"] == "easy"
    v = call(action="hint")
    h = v["bay"]["hint"]
    assert h["rung"] == 2 and h["nudge"] and h["hint"] and v["tally"]["hints"] == 1
    assert call(action="hint")["bay"]["hint"]["rung"] == 3


def test_hard_has_no_answer_step_and_no_play_it():
    call(action="difficulty", level="hard")
    call(action="hint")
    v = call(action="hint")
    assert v["bay"]["hint"]["rung"] == 2 and v["bay"]["hint"]["max"] == 2 and not v["bay"]["hint"]["can_ask"]
    v = call(action="hint")
    assert v["ok"] is False and "Hard has no answer step" in v["message"]
    assert call(action="play_answer")["ok"] is False


def test_difficulty_never_changes_a_bay_a_rule_or_a_save_and_bad_levels_are_refused():
    base = call(action="open")["bay"]
    for level in ("easy", "hard", "normal"):
        v = call(action="difficulty", level=level)
        assert v["bay"]["svg"] == base["svg"] and v["bay"]["par"] == base["par"]
    assert call(action="difficulty", level="brutal")["ok"] is False and game.get_state() == {}


def test_the_hint_functions_are_pure_and_deterministic():
    b = bays.BY_ID["tag-team"]
    one = hints.view(b, b.start, 3)
    assert one == hints.view(b, b.start, 3) and hints.next_rung(3, "normal") is None and hints.next_rung(0, "easy") == 2 and hints.rung_cap("hard") == 2
    assert hints.area_words(b, 0).startswith("in the top left") and hints.area_words(b, b.cells - 1).startswith("in the bottom right")
    assert hints.area_words(b, (b.h // 2) * b.w + b.w // 2) == "in the middle of the bay"


def test_a_saved_rung_survives_a_reload_and_a_hint_ghost_is_never_saved():
    call(action="hint")
    call(action="hint")
    state = json.loads(json.dumps(game.get_state()))
    assert state["rungs"] == {"first-pallet": 2} and state["tally"]["hints"] == 2 and "ghost" not in json.dumps(state)
    game.game.__init__()
    game.load_state(state)
    assert call(action="open")["bay"]["hint"]["rung"] == 2
