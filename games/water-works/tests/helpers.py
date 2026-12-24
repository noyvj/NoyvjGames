"""Talking to the engine the way the page does, and playing it through."""

import json

import game
import plans
import valleys


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    call(action="difficulty", level="normal")
    return call(action="reset")


def apply(plan):
    """Build a plan on the current valley the way a player would: buy each item, then turn every share to the wanted value. The last reply also carries
    every message said on the way, under "said"."""
    said = []

    def do(**request):
        reply = call(**request)
        said.append(reply["message"])
        return reply

    reply = do(action="open")
    for item in reply["valley"]["items"]:
        if item["bought"]:
            do(action="remove", item=item["id"])
    for item in plan["buy"]:
        do(action="buy", item=item)
    for channel in plan["dials"]:
        do(action="dial", channel=channel, value=0)
    for channel, value in plan["dials"].items():
        do(action="dial", channel=channel, value=value)
    return dict(call(action="open"), said=" ".join(said))


def play(valley_id, key="fair"):
    call(action="valley", id=valley_id)
    return apply(valleys.BY_ID[valley_id][key])


def play_everything(key="fair"):
    """Every valley in order (each chapter opens as the one before fills up)."""
    for valley_id in valleys.ORDER:
        play(valley_id, key)


def a_both_years_plan():
    """A Dry Years valley and a plan that leaves everyone Content in both years."""
    import model
    for valley in valleys.CHAPTERS[4]["valleys"]:
        for plan in plans.all_plans(valley):
            if model.judge(valley, plan)["both"]:
                return valley["id"], plan
    raise AssertionError("no both-years plan")
