"""RES-7: one active wish, the owner's answers, and noticing when the wished thing is there."""

import datetime
import json

from resident import books, model as m, state as st, sync, wake, wishes
from resident.games import registry
from resident.tests.test_sync import ADMIN, Stub, stub  # noqa: F401 (the fixture)


def clock(day):
    moment = datetime.datetime.fromisoformat(day + "T10:00:00+00:00")
    return lambda: moment


def run(folder, day, seed=3, **kw):
    return wake.run_wake(str(folder), fake=True, clock=clock(day), date=day, seed=seed, **kw)


def answer(folder, wish_id, status):
    books.write_json(str(folder), "owner.json", {"wishes": {wish_id: {"status": status}}})


def test_one_active_wish_and_no_second_one(tmp_path):
    first = run(tmp_path, "2026-12-01")
    assert first["wish"] is None            # not enough memories yet
    second = run(tmp_path, "2026-12-02")
    wish = second["wish"]
    assert wish["status"] == "active" and wish["look_for"]["type"] in ("mode", "game") and wish["text"].startswith("I wish for")
    assert "I made a wish" in second["diary_entry"]
    third = run(tmp_path, "2026-12-03")
    assert third["wish"] is None and [w["id"] for w in wishes.load(str(tmp_path))] == [wish["id"]]


def test_dismissing_a_wish_is_accepted_and_it_is_not_asked_again(tmp_path):
    run(tmp_path, "2026-12-01")
    old = run(tmp_path, "2026-12-02")["wish"]
    answer(tmp_path, old["id"], "dismissed")
    res = run(tmp_path, "2026-12-03")
    assert "set aside. That is fine." in res["diary_entry"] and res["wish"] is None
    assert wishes.load(str(tmp_path))[0]["status"] == "dismissed"
    later = run(tmp_path, "2026-12-04")["wish"]
    assert later and later["key"] != old["key"]


def test_done_but_not_there_is_said_honestly_and_noticed_later(tmp_path, monkeypatch):
    wishes.save(str(tmp_path), [{"id": "w-1", "key": "mode:practice_wide", "label": "a wide board", "text": "x", "status": "active",
                                 "noticed": False, "look_for": {"type": "mode", "game": "signal", "mode": "practice_wide"}}])
    answer(tmp_path, "w-1", "done")
    res = run(tmp_path, "2026-12-01")
    assert "I cannot find it in my box yet" in res["diary_entry"]
    assert wishes.load(str(tmp_path))[0] == dict(wishes.load(str(tmp_path))[0], status="done", noticed=False)


def test_a_built_wish_is_played_and_reacted_to(tmp_path):
    # "practice" stands in for a mode that has just been added to the adapter
    wishes.save(str(tmp_path), [{"id": "w-1", "key": "mode:practice", "label": "a practice board", "text": "x", "status": "active",
                                 "noticed": False, "look_for": {"type": "mode", "game": "signal", "mode": "practice"}}])
    res = run(tmp_path, "2026-12-01")
    assert res["mode"] == "practice"
    text = res["diary_entry"]
    assert "My wish is built: a practice board." in text and "I played a practice board." in text and "It is what I wished for." in text
    saved = wishes.load(str(tmp_path))[0]
    assert saved["status"] == "done" and saved["noticed"] is True
    assert "My wish is built" not in run(tmp_path, "2026-12-02")["diary_entry"]     # only once


def test_candidates_leave_out_what_exists(monkeypatch):
    keys = [c["key"] for c in wishes.candidates([])]
    assert "game:station-medic" in keys and "mode:practice_wide" in keys
    monkeypatch.setitem(registry.ADAPTERS, "station-medic", {"modes": []})
    assert "game:station-medic" not in [c["key"] for c in wishes.candidates([])]


class Says:
    name = "stub"
    detail = "stub"

    def __init__(self, text):
        self.text = text

    def generate(self, request):
        return self.text


def make_with(text):
    state = st.default_state()
    for i in range(3):
        st.add_memory(state, "Moment %d." % i, "signal")
    found = []
    return wishes.make(m.Calls(Says(text), 80, lambda: 0.0), state, found, 1, "2026-12-01", 1, "now"), found


def test_a_model_wish_must_name_an_offered_thing_and_keep_the_voice():
    wish, found = make_with("WANT: game:station-medic\nWHY: I would count the cabinet.")
    assert wish["key"] == "game:station-medic" and found == [wish] and "count the cabinet" in wish["text"]
    for bad in ("WANT: game:minecraft\nWHY: fun", "I wish for a pony", "WANT: mode:practice_wide\nWHY: I missed you."):
        assert make_with(bad)[0] is None, bad


def test_sync_fetches_the_answer_before_the_wake_and_never_writes_the_owner_note(stub, tmp_path, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setenv("NOYVJ_ADMIN_TOKEN", ADMIN)
    stub.allow_admin_put = True
    stub.notes["resident-wish"] = {"wishes": [{"id": "w-far", "key": "mode:practice_wide", "label": "a wide board", "text": "x",
                                              "status": "active", "look_for": {"type": "mode", "game": "signal", "mode": "practice_wide"}}]}
    stub.notes["resident-owner"] = {"wishes": {"w-far": {"status": "dismissed"}}}
    code = wake.main(["--fake", "--quiet", "--date", "2026-12-23", "--seed", "2", "--state-dir", str(tmp_path), "--sync", "--sync-url", stub.url])
    assert code == 0 and capsys.readouterr().err == ""
    assert stub.notes["resident-wish"]["wishes"][0]["status"] == "dismissed"
    assert "set aside" in (tmp_path / "diary.md").read_text()
    assert [r[1] for r in stub.puts() if r[1].endswith("resident-owner")] == []
    assert stub.notes["resident-owner"] == {"wishes": {"w-far": {"status": "dismissed"}}}


def test_put_note_refuses_the_owner_note():
    try:
        sync.put_note(None, "http://127.0.0.1:1", sync.NOTE_OWNER, {}, ADMIN, "")
    except sync.SyncError as exc:
        assert "only the owner" in str(exc)
    else:
        raise AssertionError("the owner note was writable")


def test_a_second_machine_cannot_leave_two_active_wishes():
    two = [{"id": "w-a", "status": "active", "label": "a"}, {"id": "w-b", "status": "active", "label": "b"}]
    wishes.notice(two, {})
    assert [w["status"] for w in two] == ["active", "dismissed"]
    assert json.dumps(two)
