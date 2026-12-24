"""RES-6: memories (one or two true moments a game) and dreams that must cite them."""

import json
import random

import pytest

from resident import books, dreams, memory, model as m, state as st, wake
from resident.usage import UsageLog


def signals(**kw):
    base = {"mode": "daily_hard", "ping_log": [["E5", 3], ["C3", 9], ["B2", 0]], "par_beaten": False, "par": 6,
            "pings_used": 3, "finished": True, "won": True, "fraction_solved": 1.0, "moves_rejected": 0,
            "overlap_readings": 1, "zero_readings": 1}
    base.update(kw)
    return base


def test_one_or_two_specific_moments_per_game():
    out = memory.moments(signals(), {}, [])
    assert len(out) == 2 and "E5" in out[0] and "C3 read 9" in out[1]
    assert "B2 was completely silent" in memory.moments(signals(overlap_readings=0), {}, [])[1]
    assert "would not take" in memory.moments(signals(moves_rejected=2), {}, [])[1]
    assert len(memory.moments(signals(ping_log=[]), {}, [])) == 1


def state_with(n):
    state = st.default_state()
    for i in range(n):
        st.add_memory(state, "Moment number %d happened." % (i + 1), "signal", now="2026-12-2%d" % (i % 9))
    return state


@pytest.mark.parametrize("text", [
    "A strange room with no sources.", "Only one [m0001].", "Invented [m0001] and [m0099].",
    "Too many [m0001] [m0002] [m0003] [m0004].", "The same [m0001] twice [m0001].",
])
def test_dreams_without_proper_citations_are_rejected(text):
    assert dreams.check_citations(text, ["m0001", "m0002", "m0003", "m0004"]) is None


def test_good_citations_are_accepted():
    assert dreams.check_citations("From [m0002] and m0001 again [m0002].", ["m0001", "m0002"]) == ["m0002", "m0001"]


class Says:
    name = "stub"
    detail = "stub"

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def generate(self, request):
        self.prompts.append((request.system, request.prompt))
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def test_a_model_dream_is_retried_once_then_dropped(tmp_path):
    state = state_with(2)
    calls = m.Calls(Says("No citations here."), 80, lambda: 0.0)
    record, rejected = dreams.dream(calls, state, str(tmp_path), 1, "2026-12-23", 1)
    assert record is None and rejected == 2 and calls.budget.used == 2 and not (tmp_path / "dreams.json").exists()
    assert not any(x["pinned"] for x in state["memories"])


def test_a_cited_dream_goes_in_the_journal_and_pins_its_memories(tmp_path):
    state = state_with(2)
    says = Says("A door.", "A door made of [m0001] and [m0002].")
    record, rejected = dreams.dream(m.Calls(says, 80, lambda: 0.0), state, str(tmp_path), 1, "2026-12-23", 1)
    assert rejected == 1 and record["cites"] == ["m0001", "m0002"] and len(record["quoted"]) == 2
    assert all(x["pinned"] for x in state["memories"])
    assert books.read_items(str(tmp_path), "dreams.json", "dreams") == [record]
    assert "[m0001] Moment number 1" in says.prompts[0][1]


def test_a_guilty_dream_is_rejected(tmp_path):
    says = Says("I missed you, said [m0001] to [m0002].")
    assert dreams.dream(m.Calls(says, 80, lambda: 0.0), state_with(2), str(tmp_path), 1, "2026-12-23", 1) == (None, 2)


def test_one_memory_is_not_enough_and_the_budget_is_respected(tmp_path):
    calls = m.Calls(Says("x"), 80, lambda: 0.0)
    assert dreams.dream(calls, state_with(1), str(tmp_path), 1, "2026-12-23", 1) == (None, 0)
    calls = m.Calls(Says("x"), 1, lambda: 0.0)
    assert dreams.dream(calls, state_with(3), str(tmp_path), 1, "2026-12-23", 1, keep=1) == (None, 0) and calls.budget.used == 0


def test_fake_dreams_always_cite_what_they_used():
    memories = state_with(5)["memories"]
    for seed in range(40):
        rng = random.Random(seed)
        chosen = dreams.pick_memories(memories, rng)
        assert chosen[0] == memories[-1] and 2 <= len(chosen) <= 3
        text = dreams.fake_dream(chosen, rng)
        assert dreams.check_citations(text, [x["id"] for x in chosen]) == [x["id"] for x in chosen]


def test_a_wake_leaves_a_dream_that_quotes_its_memories(tmp_path):
    res = wake.run_wake(str(tmp_path), fake=True, date="2026-12-23", seed=3)
    journal = json.loads((tmp_path / "dreams.json").read_text())["dreams"]
    assert journal == [res["dream"]] and set(journal[0]["cites"]) <= set(x["id"] for x in res["memories"])
    assert "dream journal" in res["diary_entry"]
    assert ["dream"] == [p for p, _s in UsageLog(str(tmp_path)).read()[0]["call_log"] if p == "dream"]
