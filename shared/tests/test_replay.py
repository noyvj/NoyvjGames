"""shared/replay.py: the shared replay format (planning/TODO.md Z-14). Known values are pinned so an accidental
format change fails loudly; test_replay_browser.py checks that shared/replay.js agrees on the same inputs."""

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import replay as rp  # noqa: E402

SCHEMA = {"game": "signal", "actions": ["ping", "mark", "clear_marks", "commit", "give_up"],
          "args": {"ping": ["r", "c"], "mark": ["r", "c"]}, "max_inputs": 120, "max_arg": 63}
RECORD = {"v": 1, "game": "signal", "seed": "2026-10-05", "mode": "easy",
          "inputs": [{"action": "ping", "r": 4, "c": 4}, {"action": "mark", "r": 2, "c": 6}, {"action": "clear_marks"},
                     {"action": "commit"}],
          "result": {"won": False, "score": 1, "stats": [5]}}
PINNED = "REPLAY-SIGNAL-68534-C1J6R-PK2C1-D60TG-8SB1E-DWG80-040G0-G41G2-0C0GA-MJ8E"


def test_pinned_code_and_round_trip():
    code = rp.encode(RECORD, SCHEMA)
    assert code.startswith("REPLAY-SIGNAL-")
    d = rp.decode(code, SCHEMA)
    assert d["ok"] and d["record"] == RECORD and d["code"] == code and d["verified"] is False
    assert code == PINNED


def test_body_layout_is_the_documented_one():
    data = rp._from_b32("".join(rp.encode(RECORD, SCHEMA).split("-")[2:])[:-4])
    assert data[0] == 0x32                          # version 1, has result, lost, one stat
    assert data[1] == 10 and bytes(data[2:12]) == b"2026-10-05"
    assert data[12] == 4 and bytes(data[13:17]) == b"easy"
    assert data[17] == 4                            # four inputs
    assert data[18:] == [0, 4, 4, 1, 2, 6, 2, 3, 1, 5]


def test_unfinished_record_has_no_result():
    rec = dict(RECORD, result=None)
    d = rp.decode(rp.encode(rec, SCHEMA), SCHEMA)
    assert d["ok"] and d["record"]["result"] is None


def test_forgiving_about_case_spaces_dashes_and_lookalikes():
    code = rp.encode(RECORD, SCHEMA)
    for text in (code.lower(), " " + code.replace("-", " ") + " ", code.replace("-", ""), code.replace("-", "–"),
                 code.replace("0", "O").replace("1", "L"), " " + code):
        assert rp.decode(text, SCHEMA)["code"] == code, text


def test_decode_refusals():
    code = rp.encode(RECORD, SCHEMA)
    other = dict(SCHEMA, game="tide")
    assert rp.decode(code, other)["error"] == "wrong-game"
    assert rp.decode("", SCHEMA)["error"] == "empty" and rp.decode(None, SCHEMA)["error"] == "empty"
    assert rp.decode("x" * 3001, SCHEMA)["error"] == "too-long"
    assert rp.decode("hello", SCHEMA)["error"] == "format"
    assert rp.decode(code[:-1] + ("0" if code[-1] != "0" else "1"), SCHEMA)["error"] == "checksum"
    assert rp.decode(code, {"game": "x"})["error"] == "game"


def craft(data, game="signal"):
    body = rp._to_b32(data)
    prefix = rp.prefix_for(game)
    return "REPLAY-%s-%s-%s" % (prefix, rp._group(body), rp._checksum(prefix, body))


def test_forged_bodies_with_a_correct_checksum_are_refused():
    seed = [10] + list(b"2026-10-05")
    ok = [0x20] + seed + [4] + list(b"easy") + [1, 3]
    assert rp.decode(craft(ok), SCHEMA)["ok"]
    bad = {
        "future version": [0x40] + seed[:] + [0, 1],
        "reserved bit": [0x21] + seed + [0, 1],
        "stats without result": [0x22] + seed + [0, 1],
        "unknown action index": [0x20] + seed + [0, 1, 9],
        "action out of table": [0x20] + seed + [4] + list(b"easy") + [1, 200],
        "truncated args": [0x20] + seed + [0, 1, 0, 4],
        "trailing bytes": ok + [0],
        "seed too long": [0x20, 33] + [65] * 33 + [0, 0],
        "bad seed text": [0x20, 3] + list(b"a b") + [0, 0],
        "bad mode text": [0x20] + seed + [3] + list(b"A B") + [0],
        "too many inputs": [0x20] + seed + [0] + rp._varint(121) + [3] * 121,
        "arg over max": [0x20] + seed + [0, 1, 0, 64, 1],
        "non-canonical varint": [0x20] + seed + [0, 0x81, 0x00],
        "empty": [],
    }
    for name, data in bad.items():
        assert rp.decode(craft(data), SCHEMA)["ok"] is False, name


def hostile_records():
    r = copy.deepcopy(RECORD)
    out = [None, 5, "x", [], {}, dict(r, v=2), dict(r, v=0), dict(r, v=True), dict(r, v="1"), dict(r, game="tide"),
           dict(r, seed=""), dict(r, seed="x" * 33), dict(r, seed="a b"), dict(r, seed=5), dict(r, mode="HARD"),
           dict(r, mode="x" * 9), dict(r, mode=3), dict(r, inputs="no"), dict(r, inputs=[{"action": "ping", "r": 1}]),
           dict(r, inputs=[{"action": "ping", "r": -1, "c": 0}]), dict(r, inputs=[{"action": "ping", "r": 64, "c": 0}]),
           dict(r, inputs=[{"action": "ping", "r": True, "c": 0}]), dict(r, inputs=[{"action": "ping", "r": 1.5, "c": 0}]),
           dict(r, inputs=[{"action": "ping", "r": "1", "c": 0}]), dict(r, inputs=[{"action": "boot"}]),
           dict(r, inputs=[{"action": "__proto__"}]), dict(r, inputs=["ping"]), dict(r, inputs=[None]),
           dict(r, inputs=[{"action": "commit"}] * 121), dict(r, result="won"), dict(r, result={"won": 1, "score": 1}),
           dict(r, result={"won": True, "score": -1}), dict(r, result={"won": True, "score": 2 ** 31}),
           dict(r, result={"won": True, "score": 1, "stats": [1, 2, 3]}), dict(r, result={"won": True, "score": 1, "stats": ["a"]})]
    return out


def test_hostile_records_are_rejected_and_never_raise():
    for rec in hostile_records():
        v = rp.validate(rec, SCHEMA)
        assert v["ok"] is False and v["record"] is None and v["message"], rec
        try:
            rp.encode(rec, SCHEMA)
        except rp.ReplayError as e:
            assert e.reason == v["reason"]
        else:
            raise AssertionError(rec)
    assert rp.validate(RECORD, None)["ok"] is False and rp.validate(RECORD, {"game": "signal"})["ok"] is False


def test_validate_drops_unknown_keys_and_copies():
    rec = copy.deepcopy(RECORD)
    rec["extra"] = "<script>"
    rec["inputs"][0]["name"] = "Alex"
    rec["inputs"][3]["r"] = 3                       # an argument the action does not take is dropped
    v = rp.validate(rec, SCHEMA)
    assert v["ok"] and v["record"] == RECORD
    v["record"]["inputs"].append({"action": "commit"})
    assert rec["inputs"][-1] == RECORD["inputs"][-1] | {"r": 3}     # the caller's record is untouched


def test_caps_hold_at_the_limits():
    full = dict(RECORD, inputs=[{"action": "ping", "r": 63, "c": 63}] * 120)
    assert rp.decode(rp.encode(full, SCHEMA), SCHEMA)["record"] == full
    assert len(rp.encode(full, SCHEMA)) < rp.MAX_INPUT_LEN
    wide = dict(SCHEMA, max_inputs=10 ** 6, max_arg=10 ** 9)
    assert rp.validate(dict(RECORD, inputs=[{"action": "commit"}] * 201), wide)["ok"] is False
    assert rp.validate(dict(RECORD, inputs=[{"action": "ping", "r": 65536, "c": 0}]), wide)["ok"] is False
    assert len(rp.encode(dict(RECORD, inputs=[{"action": "commit"}] * 200), wide)) < rp.MAX_INPUT_LEN


def counter_engine(calls):
    """A tiny engine: every accepted request bumps its own counter, so a fresh engine gives the same frames."""
    state = {"n": 0}

    def handle(req):
        calls.append(req)
        if req["action"] == "ping" and req["r"] == 9:
            return {"ok": False, "error": "nope"}
        state["n"] += 1
        return {"ok": True, "message": "did " + req["action"], "view": {"n": state["n"]}}

    return handle


def test_replay_driver_is_deterministic_and_validates_first():
    calls = []
    rec = dict(RECORD, inputs=[{"action": "ping", "r": 1, "c": 1}, {"action": "ping", "r": 9, "c": 1}, {"action": "commit"}])
    a = rp.replay(counter_engine(calls), rec, SCHEMA, [{"action": "boot"}])
    b = rp.replay(counter_engine(calls), rec, SCHEMA, [{"action": "boot"}])
    assert a["ok"] and a["steps"] == 3 and a["rejected"] == 1
    assert json.dumps(a) == json.dumps(b)
    assert [f["i"] for f in a["frames"]] == [0, 1, 2, 3]
    assert a["frames"][2]["ok"] is False and a["frames"][2]["view"] == a["frames"][1]["view"]
    assert a["frames"][0]["view"] == {"n": 1} and a["frames"][0]["request"] is None
    n = len(calls)
    bad = rp.replay(counter_engine(calls), dict(RECORD, v=9), SCHEMA, [{"action": "boot"}])
    assert bad["ok"] is False and bad["error"] == "version" and len(calls) == n       # the engine was never called


def test_a_raising_engine_becomes_a_rejected_step():
    def handle(req):
        if req["action"] == "mark":
            raise RuntimeError("boom")
        return {"ok": True, "view": 1}

    out = rp.replay(handle, RECORD, SCHEMA, [{"action": "boot"}])
    assert out["ok"] and out["rejected"] == 1 and "boom" in out["frames"][2]["message"]
    failing = rp.replay(lambda req: {"ok": False, "error": "no"}, RECORD, SCHEMA, [{"action": "boot"}])
    assert failing["ok"] is False and failing["error"] == "start"
