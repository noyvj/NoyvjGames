"""Every one of the thirty Evenings, proved: a plan delivers everything, the stored fewest-lines plan is real and fewest, faults matter, the rules
are a pure function and the words are gentle."""

import re
from pathlib import Path

import pytest

import evenings
import net
import plan
import solver

GAME_DIR = Path(__file__).resolve().parent.parent
FAULTS = {"forgets", "echo", "ignores", "shy"}


def test_thirty_evenings_in_five_chapters_of_six_with_nets_of_four_to_fourteen():
    assert len(evenings.ORDER) == 30 and len(set(evenings.ORDER)) == 30
    assert [len(c["evenings"]) for c in evenings.CHAPTERS] == [6] * 5
    assert len(set(evenings.NAMES)) == 30
    sizes = [len(plan.Evening(evenings.BY_ID[i]).nodes) for i in evenings.ORDER]
    assert min(sizes) >= 3 and max(sizes) == 14 and sum(sizes[24:]) > sum(sizes[:6]) * 2
    assert {evenings.BY_ID[i]["at"] for i in evenings.ORDER} == set(net.ORDER), "every station can be lit"


@pytest.mark.parametrize("eid", evenings.ORDER)
def test_the_evening_is_well_formed_and_deliverable_in_exactly_its_par(eid):
    data = evenings.BY_ID[eid]
    ev = plan.Evening(data)
    assert data["at"] in ev.nodes and set(ev.faults) <= FAULTS
    assert all(net.link_id(a, b) in {net.link_id(*w) for w in net.WIRING} for a, b, _k in data["links"])
    assert ("ignores" in ev.faults) == (ev.ignored in ev.links and ev.links.get(ev.ignored) != "down")
    assert all(1 <= ev.by(m) <= ev.beats for m in ev.ids) and 1 <= ev.hold <= 3 and ev.beats <= 9
    best = solver.solve(ev)
    assert best is not None, "not deliverable"
    assert plan.lines_in(best) == data["par"]
    state = plan.replay(ev, data["ref"])
    assert state is not None and plan.grade(ev, state) == "delivered" and plan.lines_in(data["ref"]) == data["par"]


@pytest.mark.parametrize("eid", [i for i in evenings.ORDER if set(evenings.BY_ID[i].get("faults", ())) - {"shy"}])
def test_reading_the_fault_card_matters(eid):
    """A best plan made for a clear-headed Wick does not deliver everything for this one."""
    from make_evenings import careless
    data = evenings.BY_ID[eid]
    assert not careless(data, plan.Evening(data), data["par"])


def test_each_chapter_teaches_what_it_says():
    faults = [set(f for e in c["evenings"] for f in e.get("faults", ())) for c in evenings.CHAPTERS]
    assert faults[0] == {"shy"} and "echo" in faults[2] and {"forgets", "ignores"} <= faults[3] and faults[4] == FAULTS
    assert not any(k == "flaky" for e in evenings.CHAPTERS[0]["evenings"] + evenings.CHAPTERS[1]["evenings"] for _a, _b, k in e["links"])
    assert all(any(k == "flaky" for _a, _b, k in e["links"]) for e in evenings.CHAPTERS[2]["evenings"])


def test_the_rules_are_a_pure_function():
    ev = plan.Evening(evenings.BY_ID["c5e6"])
    ref = evenings.BY_ID["c5e6"]["ref"]
    assert plan.replay(ev, ref) == plan.replay(ev, ref)
    for name in ("plan.py", "solver.py", "net.py", "wick.py", "game.py", "view.py", "hints.py"):
        text = (GAME_DIR / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(random|time|datetime|secrets)\b", text, re.M), name


def test_wicks_mood_depends_only_on_what_has_arrived():
    import wick
    assert wick.mood(0, 3) == {"words": "Listening", "lamps": 1}
    assert wick.mood(1, 3) == wick.mood(2, 3) == {"words": "Hopeful", "lamps": 2}
    assert wick.mood(3, 3) == {"words": "Bright", "lamps": 3}


def test_no_words_of_harm_anywhere():
    banned = re.compile(r"\b(die|dies|died|dying|death|dead|kill\w*|suicid\w*|self[- ]harm|hate myself|worthless|useless|blood)\b", re.I)
    for path in list(GAME_DIR.glob("*.py")) + [GAME_DIR / "index.html", GAME_DIR / "changelog.json"] + list(GAME_DIR.glob("app*.js")):
        found = banned.search(path.read_text(encoding="utf-8"))
        assert not found, (path.name, found.group(0))
