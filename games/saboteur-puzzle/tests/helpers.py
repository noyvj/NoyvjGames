"""Play the engine the way the page does, through `handle`."""

import json

import cases
import game


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh():
    h("reset", level="normal")
    return h("open")


def wrong_choice(data):
    n = len(data["crew"])
    others = [p for p in range(n) if p not in data["answer"]]
    return others[:len(data["answer"])]


def close(case_id, **extra):
    h("case", id=case_id)
    return h("name", who=list(cases.BY_ID[case_id]["answer"]), **extra)


def close_all():
    out = None
    for case_id in cases.ORDER:
        out = close(case_id)
        assert out["case"]["solved"], (case_id, out["message"])
    return out
