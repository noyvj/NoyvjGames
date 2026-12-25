"""Talking to the engine the way the page does, playing it through, and remembering the brute-force survey of each round."""

import functools
import json

import assign
import game
import rounds
import rules


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    call(action="difficulty", level="normal")
    return call(action="reset")


@functools.lru_cache(maxsize=None)
def survey(rid):
    return assign.survey(rounds.BY_ID[rid])


def apply(plan):
    """Build a plan on the current round the way a player would: empty it, then place each household."""
    reply = call(action="restart")
    for home, who in plan.items():
        reply = call(action="place", household=who, home=home)
    return call(action="open") if not plan else reply


def play(rid, plan=None):
    call(action="round", id=rid)
    return apply(plan if plan is not None else rounds.BY_ID[rid]["best"])


def play_everything():
    """Every round in order (each chapter opens as the one before fills up)."""
    for rid in rounds.ORDER:
        play(rid)


def plan_housing(household):
    """(round id, an accepted plan that houses this household) from any round."""
    for rid in rounds.ORDER:
        round_ = rounds.BY_ID[rid]
        if household not in survey(rid)["housed"]:
            continue
        for plan in assign.all_assignments(round_):
            if household in plan.values() and rules.judge(round_, plan)["stamp"]:
                return rid, plan
    raise AssertionError("nobody can house " + household)
