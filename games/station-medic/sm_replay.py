"""Station Medic's replay (FY-D4, the shared format shared/replay.py): a shift's accepted actions fed back through the real
rules, one frame after each step, so the Replay panel can play, pause, step and scrub it.

A record's seed is a shift id ("3-2"), its mode the difficulty it was played on (it only names the seal), its inputs the
actions of `shift.from_token` written as whole numbers (SCHEMA). Its result is only a claim; the seal shown is recomputed.
`shift.Case.apply` is pure, so a replay never touches the player's game, save or Record. This module and shared/replay.py are
a lazy pack (modules.json): they load the first time a replay is watched."""

import json

import replay as shared_replay

import lexicon as lx
import shift as sh

SCHEMA = {
    "game": "station-medic",
    "actions": ["scan", "treat", "band", "robot", "isolate", "release", "comfort", "borrow"],   # order is part of the code: append only
    "args": {"scan": ["p", "t"], "treat": ["p", "x"], "band": ["p"], "robot": ["p"], "isolate": ["p"], "release": ["p"],
             "comfort": ["p"], "borrow": ["item"]},
    "max_inputs": 200,
    "max_arg": 99,
}
GRADE_NAMES = {1: "Rough", 2: "Steady", 3: "Clean"}
READINGS = ("not scanned", "clear", "positive")


def _refuse(error, message):
    return {"ok": False, "error": error, "message": message}


def _frame(case, st, mode):
    cost, done = case.total_cost(st), case.done(st)
    patients = []
    for p, pd in enumerate(case.patients):
        pat = st[1][p]
        readings = ["%s: %s" % (lx.TEST_BY_ID[tid]["name"], READINGS[pat[sh.READ][t] + 1])
                    for t, tid in enumerate(case.tests) if pat[sh.READ][t] != -1]
        patients.append({"name": pd.name, "settled": bool(pat[sh.CLOSED]), "cost": pat[sh.COST], "room": bool(pat[sh.ISO]), "readings": readings})
    shelves = [{"name": lx.ITEM_NAME[i], "count": st[0][k]} for k, i in enumerate(case.items)]
    return {"title": case.title, "patients": patients, "shelves": shelves, "cost": cost, "done": done,
            "seal": GRADE_NAMES[sh.grade_for(cost, mode or "normal")] if done else ""}


def replay_record(case_for, record):
    """Replay a record (a dict). `case_for(shift id)` gives the compiled Case, or None when there is no such shift on the page.
    Returns shared.replay.replay's answer ({ok, frames, steps, rejected, record}) or {ok: False, error, message}."""
    checked = shared_replay.validate(record, SCHEMA)
    if not checked["ok"]:
        return _refuse(checked["reason"], checked["message"])
    rec = checked["record"]
    case = case_for(rec["seed"])
    if case is None:
        return _refuse("seed", "That replay is for a shift this game does not have.")
    st = [case.new_state()]

    def step(request):
        if request["action"] == "open":                 # the start step only shows the shift
            return {"ok": True, "message": None, "view": _frame(case, st[0], rec["mode"])}
        token = sh.to_token([request["action"]] + [request[n] for n in SCHEMA["args"][request["action"]]])
        new, info = case.apply(st[0], sh.from_token(token))
        if new is None:
            return {"ok": False, "message": info["msg"], "view": None}
        st[0] = new
        return {"ok": True, "message": info["msg"], "view": _frame(case, new, rec["mode"])}

    return shared_replay.replay(step, rec, SCHEMA, [{"action": "open"}], lambda resp: resp.get("view"))


def run(case_for, text):
    """The entry point behind game.replay_run(): JSON text of a record in, JSON text of the answer out. Never raises."""
    try:
        if not isinstance(text, str) or len(text) > shared_replay.MAX_JSON_LEN:
            return json.dumps(_refuse("too-long", "That replay is too large."))
        return json.dumps(replay_record(case_for, json.loads(text)))
    except Exception as exc:  # noqa: BLE001 -- the page must never see a raw traceback
        return json.dumps(_refuse("engine", "The replay could not run (%s)." % exc))
