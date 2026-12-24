"""R4-HCMO-10: the list of past jobs and watching one again."""
import json

import game
import pastjobs


def _send(**request):
    return json.loads(game.handle(json.dumps(request)))


def _finish_a_job(seed=11):
    _send(action="new_career", seed=seed)
    view = _send(action="open")["view"]
    _send(action="take_job", target=view["board"][0]["id"])
    view = _send(action="to_recruit")["view"]
    for card in view["offer"][:5]:
        _send(action="hire", crew=card["id"])
    _send(action="confirm_crew")
    _send(action="place", lane=0, beat=0, cell="sweet_talk")
    _send(action="start_heist")
    _send(action="skip")
    payout = _send(action="finish")["view"]["payout"]
    board = _send(action="back_to_board")["view"]
    return payout, board


def test_a_finished_job_joins_the_list_and_replays_the_same_night():
    payout, board = _finish_a_job()
    assert [h["net"] for h in board["history"]] == [payout["net"]]
    before = game.get_state()
    replay = _send(action="replay", index=0)["replay"]
    assert replay["net"] == payout["net"] and replay["title"] == payout["title"]
    assert {e["beat"] for e in replay["events"]} == set(range(len(replay["beats"])))
    assert game.get_state() == before        # watching changes nothing
    for bad in (-1, 1, "0", None, True):
        assert _send(action="replay", index=bad)["replay"] is None


def test_the_list_survives_a_save_and_junk_is_dropped():
    _finish_a_job()
    saved = game.get_state()
    game.load_state(json.loads(json.dumps(saved)))
    assert game.get_state()["history"] == saved["history"]
    good = saved["history"][0]
    junk = [None, {}, dict(good, target="nowhere"), dict(good, crew=["x"] * 5), dict(good, net="lots"), good]
    game.load_state(dict(saved, history=junk))
    assert game.get_state()["history"] == [good]
    old = {k: v for k, v in saved.items() if k != "history"}
    game.load_state(old)
    assert "history" not in game.get_state()


def test_the_list_is_capped_and_a_retry_replaces_its_entry():
    entries = []
    for seed in range(20):
        entries = pastjobs.record(entries, {"target": "t", "seed": seed})
    assert len(entries) == pastjobs.LIMIT and entries[0]["seed"] == 19
    again = pastjobs.record(entries, {"target": "t", "seed": 15, "attempt": 2})
    assert again[0]["attempt"] == 2 and [e["seed"] for e in again].count(15) == 1
