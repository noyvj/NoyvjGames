"""RES-10: requests for access, something new or anything else, and reading the owner's answer."""

import datetime
import json
import random

from resident import asks, books, catalog, model as m, prompts, state as st, wake
from resident.games import registry
from resident.tests.test_wishes import Says

GAMES = [{"slug": "a-game", "name": "A Game", "built": True, "adapter": False, "pitch": "p"},
         {"slug": "signal", "name": "Signal", "built": True, "adapter": True, "pitch": "p"},
         {"slug": "later", "name": "Later", "built": False, "adapter": False, "pitch": "p"}]


def state_with(memories=3, wakes=1, **moods):
    state = st.default_state()
    for i in range(memories):
        st.add_memory(state, "Moment %d." % i, "signal")
    state["counters"]["wakes"] = wakes
    state["moods"].update(moods)
    return state


def ask(state, requests, text=None, seed=1, verdict="middling", day="2026-12-01", games=GAMES):
    model = Says(text) if text else m.FakeModel(seed)
    return asks.make(m.Calls(model, 80, lambda: 0.0), state, requests, verdict, seed, day, 1, "now", games=games)


def test_a_bored_ohm_asks_for_access_to_a_built_game_with_no_door():
    requests = []
    item = ask(state_with(boredom=0.9), requests)
    assert item["kind"] == "access" and item["game"] == "a-game" and item["status"] == "open" and requests == [item]
    assert "A Game" in item["text"]


def test_the_pace_and_the_three_open_limit():
    requests = []
    assert ask(state_with(memories=1), requests) is None
    assert ask(state_with(wakes=1), requests)
    assert ask(state_with(wakes=2), requests, day="2026-12-02") is None        # two wakes apart
    assert ask(state_with(wakes=3), requests, day="2026-12-03")
    assert ask(state_with(wakes=5), requests, day="2026-12-05")
    assert ask(state_with(wakes=7), requests, day="2026-12-07") is None        # three waiting
    assert len(set(r["text"] for r in requests)) == 3


def test_model_requests_are_checked():
    good = ask(state_with(), [], "KIND: other\nGAME: none\nTEXT: Could the dial be a little brighter?")
    assert good["kind"] == "other" and good["game"] is None
    for bad in ("KIND: access\nGAME: signal\nTEXT: May I?", "KIND: access\nGAME: later\nTEXT: May I?",
                "KIND: money\nTEXT: please", "KIND: other\nTEXT: Please come back, I am lonely.", "no lines at all"):
        assert ask(state_with(), [], bad) is None, bad


def test_fake_ideas_keep_the_voice():
    for text in asks.NEW_IDEAS + asks.OTHER_IDEAS:
        assert prompts.voice_ok(text), text


def test_answers_are_read_once_and_say_what_happens_next(monkeypatch):
    requests = [{"id": "r-1", "kind": "access", "game": "a-game", "game_name": "A Game", "text": "x", "status": "open"},
                {"id": "r-2", "kind": "new", "text": "A broken tile please.", "status": "open"},
                {"id": "r-3", "kind": "other", "text": "Read a dream.", "status": "open"}]
    news = asks.notice(requests, {"r-1": "approved", "r-2": "dismissed", "r-3": "nonsense"})
    assert [r["status"] for r in requests] == ["approved", "dismissed", "open"]
    assert "needs a door" in news[0] and "was no. That is fine." in news[1] and len(news) == 2
    assert asks.notice(requests, {"r-1": "dismissed"}) == []
    state = state_with(0)
    asks.remember(state, requests, {"r-1", "r-2", "r-3"}, "now")
    said = [x["text"].rsplit(". ", 1)[-1] for x in state["memories"]]
    assert said == ["The answer was yes.", "The answer was no."]
    monkeypatch.setitem(registry.ADAPTERS, "a-game", {"modes": []})
    again = [dict(requests[0], status="open")]
    assert "I can play it" in asks.notice(again, {"r-1": "approved"})[0]


def test_the_next_wake_reads_the_answer(tmp_path):
    def clock(day):
        moment = datetime.datetime.fromisoformat(day + "T10:00:00+00:00")
        return lambda: moment

    first = wake.run_wake(str(tmp_path), fake=True, clock=clock("2026-12-01"), date="2026-12-01", seed=2)
    item = first["request"]
    assert item and "request list" in first["diary_entry"]
    books.write_json(str(tmp_path), "owner.json", {"requests": {item["id"]: {"status": "approved"}}})
    second = wake.run_wake(str(tmp_path), fake=True, clock=clock("2026-12-02"), date="2026-12-02", seed=3)
    assert "was approved" in second["diary_entry"]
    saved = json.loads((tmp_path / "requests.json").read_text())["requests"]
    assert saved[0]["status"] == "approved"
    assert any(x["text"].startswith("Asked for") for x in second["state"]["memories"])
    third = wake.run_wake(str(tmp_path), fake=True, clock=clock("2026-12-03"), date="2026-12-03", seed=4)
    assert "was approved" not in third["diary_entry"]


def test_only_built_doorless_games_are_offered_from_the_real_catalogue():
    offered = asks.open_games([], catalog.load(), random.Random(3))
    assert offered and all(g["built"] and not g["adapter"] for g in offered)
