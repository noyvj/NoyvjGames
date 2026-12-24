"""The engine through `handle`: seats never leak the other half, answers, Pim, hints, invites and the save."""

import json
import random

import pytest

import achievements
import game
import invite
import jobs
import words
from helpers import call, fresh, solve_job


def _values(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from _values(v)
    elif isinstance(node, list):
        for v in node:
            yield from _values(v)
    else:
        yield node


def test_a_seat_is_only_ever_sent_its_own_half():
    fresh()
    for job_id in jobs.ORDER[::5]:
        call({"action": "job", "id": job_id})
        for i in range(len(jobs.kinds_of(job_id))):
            call({"action": "module", "i": i})
            for seat in ("panel", "manual"):
                view = call({"action": "seat", "mode": "pair", "seat": seat})
                module = view["module"]
                assert (module["panel"] is None) == (seat == "manual") and (module["manual"] is None) == (seat == "panel")
                assert module["pim"] is None and "answer" not in module and not module["hint"]["answer"] and "opened_with" not in module


def test_a_wrong_answer_costs_nothing_and_the_right_one_opens():
    fresh()
    module = jobs.modules("c1j1")[0]
    wrong = next(str(n) for n in range(1, 7) if str(n) != module["answer"])
    view = call({"action": "answer", "value": wrong})
    assert not view["ok"] and "Not quite" in view["message"] and view["module"]["solved"] == 0 and view["module"]["tries"] == 1
    assert not call({"action": "answer", "value": "9"})["ok"] and call({"action": "open"})["module"]["tries"] == 1
    view = call({"action": "answer", "value": module["answer"]})
    assert view["ok"] and view["module"]["solved"] == 1 and view["module"]["opened_with"]
    view = solve_job("c1j1")
    assert view["job"]["done"] and view["stats"]["jobs"] == 1 and view["stats"]["friend"] == 0


def test_every_job_can_be_opened_solo_and_every_achievement_is_reachable():
    fresh()
    for job_id in jobs.ORDER:
        solve_job(job_id)
    for seat_job in jobs.ORDER[:5]:
        call({"action": "seat", "mode": "pair", "seat": "manual"})
        solve_job(seat_job)
    call({"action": "seat", "mode": "solo", "seat": "panel"})
    for _ in range(10):
        job_id = call({"action": "practice"})["job"]["id"]
        solve_job(job_id)
    for _ in range(3):
        call({"action": "hint"})
    view = call({"action": "open"})
    assert view["achievements_summary"]["earned"] == achievements.TOTAL_ACHIEVEMENTS == 14
    assert view["goals"] == [] and all(w["done"] for w in view["wall"]) and sum(w["pair"] for w in view["wall"]) == 5


def test_pim_answers_every_question_about_the_other_half_and_the_questions_suffice():
    fresh()
    seen = set()
    for job_id in jobs.ORDER:
        for module in jobs.modules(job_id):
            kit = jobs.KINDS[module["kind"]]
            for seat in ("panel", "manual"):
                questions = kit.questions(module, seat)
                assert len({q[0] for q in questions}) == len(questions) <= 12
                text = " ".join(q[2] for q in questions)
                for token in text.split("{")[1:]:
                    assert token.split("}")[0] in words.GLYPHS, text
                seen.add((module["kind"], seat))
    assert len(seen) == 10
    view = call({"action": "open"})
    first = view["module"]["pim"]["questions"][0]["id"]
    view = call({"action": "ask", "q": first})
    view = call({"action": "ask", "q": first})
    assert view["stats"]["pim"] == 1 and len(view["module"]["pim"]["log"]) == 1
    assert not call({"action": "ask", "q": "nonsense"})["ok"]
    call({"action": "ask", "q": view["module"]["pim"]["questions"][1]["id"]})
    assert len(call({"action": "open", "level": "hard"})["module"]["pim"]["log"]) == 1
    assert len(call({"action": "open", "level": "normal"})["module"]["pim"]["log"]) == 2


def test_difficulty_never_changes_the_puzzle():
    fresh()
    views = [call({"action": "open", "level": level}) for level in ("easy", "normal", "hard")]
    assert views[0]["module"]["panel"] == views[1]["module"]["panel"] == views[2]["module"]["panel"]


def test_hints_open_a_step_at_a_time_and_in_a_pair_show_only_your_half():
    fresh()
    for n in (1, 2, 3):
        view = call({"action": "hint"})
        assert view["module"]["hint"]["rung"] == n
    assert view["module"]["hint"]["answer"][0].startswith("Let go") and not call({"action": "hint"})["ok"]
    view = call({"action": "seat", "mode": "pair", "seat": "manual"})
    assert all(line.startswith("Your half") for line in view["module"]["hint"]["answer"])


def test_invites_accept_only_a_job_and_a_seat():
    assert invite.parse("C3J2", "manual") == ("c3j2", "manual") and invite.parse("k7f2q", "panel") == ("e:K7F2Q", "panel")
    for code, role in (("c7j1", "panel"), ("c1j1", "admin"), ("", "panel"), ("<script>", "panel"), ("K7F2Q0", "panel"), ("K0F2Q", "panel"),
                       (None, "panel"), ("c1j1", None), ("c1j1&answer=1", "panel"), (5, "panel")):
        assert invite.parse(code, role) is None, (code, role)
    fresh()
    here = call({"action": "seat", "mode": "pair", "seat": "panel"})
    assert here["invite"]["query"] == "join=C1J1&role=manual"
    there = call({"action": "join", "code": "C1J1", "role": "manual"})
    assert there["mode"] == "pair" and there["seat"] == "manual" and there["job"]["id"] == "c1j1"
    assert not call({"action": "join", "code": "zz", "role": "panel"})["ok"]


def test_a_fresh_game_saves_as_nothing_and_a_played_one_round_trips():
    fresh()
    assert game.get_state() == {}
    solve_job("c2j3")
    call({"action": "ask", "q": call({"action": "open"})["module"]["pim"]["questions"][0]["id"]})
    call({"action": "hint"})
    call({"action": "seat", "mode": "pair", "seat": "manual"})
    call({"action": "practice"})
    state = json.loads(json.dumps(game.get_state()))
    assert "first_lock" in state["achievements_earned"]
    fresh()
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state


@pytest.mark.parametrize("bad", [None, [], "x", 5, {"current": "zz", "module": 99, "mode": 3, "seat": "x", "solved": {"c1j1": {"9": 1, "0": "y"},
                                 "nope": {}}, "asked": {"c1j1": {"0": [1, None]}}, "rungs": [], "pim_questions": -1, "next_code": True}])
def test_a_broken_save_never_crashes(bad):
    game.load_state(bad)
    assert "error" not in call({"action": "open"}) and game.get_state() == {}


def test_random_requests_never_error():
    rng = random.Random(7)
    fresh()
    actions = ([{"action": "open"}, {"action": "hint"}, {"action": "next"}, {"action": "practice"}, {"action": "dismiss_intro"}]
               + [{"action": "module", "i": i} for i in range(6)] + [{"action": "step", "by": b} for b in (-1, 1)]
               + [{"action": "answer", "value": v} for v in ("1", "0,1,2", "123", "UURR", "anchor,bell,comet,drop", "anchor,anchor,bell,comet", None, 3)]
               + [{"action": "ask", "q": q} for q in ("count", "key1", "safe", "order", "crack", "row0", None)]
               + [{"action": "seat", "mode": m, "seat": s} for m in ("solo", "pair", "x") for s in ("panel", "manual")]
               + [{"action": "code", "code": c} for c in ("K7F2Q", "zz", "c4j4", None)])
    for _ in range(600):
        reply = call(rng.choice(actions))
        assert "error" not in reply, reply
