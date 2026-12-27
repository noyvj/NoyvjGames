"""The study tools' engine side (study.py): they only ever give out what the player has already found."""


def test_lanes_hold_only_found_moments_in_date_order(p):
    before = p.call("lanes")["lanes"]
    assert before["rows"] == [] and before["total"] > 0
    p.solve()
    lanes = p.call("lanes")["lanes"]
    learned = p.m._prog("presidents-sample")["learned"]
    assert {r["id"] for r in lanes["rows"]} == set(learned)
    assert [r["sort"] for r in lanes["rows"]] == sorted(r["sort"] for r in lanes["rows"])
    for row in lanes["rows"]:
        assert row["lane"] == "set" or row["lane"] in lanes["lanes"]
        assert len(row["sources"]) >= 3 and row["date_label"]


def test_lanes_change_nothing(p):
    p.solve()
    before = p.m.get_state()
    assert p.call("lanes")["dirty"] is False
    assert p.m.get_state() == before


def test_a_card_never_dates_a_moment_that_has_not_been_found(p):
    event = p.puzzle().answer[0]
    hidden = p.call("card", event=event)["card"]
    assert hidden["found"] is False and hidden["publishers"]
    assert "date_label" not in hidden and "sources" not in hidden
    p.solve()
    shown = p.call("card", event=event)["card"]
    assert shown["found"] and shown["date_label"] and len(shown["sources"]) >= 3
    assert all(s["institution"] and s["url"] for s in shown["sources"])
    assert not p.call("card", event="no-such")["ok"]


def test_notes_are_kept_saved_and_merged_and_old_saves_load(p):
    g = p.m
    assert "notes" not in g.get_state()
    claim = next(iter(g.SETS["presidents-sample"].claims))
    assert p.call("note_add", text="  Check this again  ", claim=claim)["view"]["notes"][0]["text"] == "Check this again"
    assert not p.call("note_add", text="   ")["ok"]
    assert not p.call("note_add", text="Check this again", claim=claim)["ok"]
    state = g.get_state()
    assert state["notes"] == {"presidents-sample": [{"text": "Check this again", "claim": claim}]}
    g.reset_engine()
    g.load_state(state)
    g.load_state(state)
    assert g.get_state()["notes"] == state["notes"]
    g.load_state({"notes": {"presidents-sample": [{"text": 5}, "x", {"text": "kept", "claim": "nope"}], "other": [1]}})
    assert [n["text"] for n in g.get_state()["notes"]["presidents-sample"]] == ["Check this again", "kept"]
    old = {k: v for k, v in state.items() if k != "notes"}
    g.reset_engine()
    g.load_state(old)
    assert "notes" not in g.get_state()
    p.call("note_add", text="one")
    assert p.call("note_delete", n=0)["view"]["notes"] == []
    assert not p.call("note_delete", n=0)["ok"]


def test_highlights_join_are_saved_and_need_the_passage_to_be_open(p):
    g = p.m
    a = g.SETS["presidents-sample"].accounts[0]
    key = "%s/%s" % (a["id"], a["passages"][0]["id"])
    assert not p.call("mark_add", passage=key, start=0, end=5)["ok"]
    g._prog("presidents-sample")["learned"].add(a["event"])
    p.call("mark_add", passage=key, start=0, end=5)
    view = p.call("mark_add", passage=key, start=3, end=9)["view"]
    assert view["marks"] == {key: [[0, 9]]}
    assert not p.call("mark_add", passage=key, start=9, end=9)["ok"]
    assert not p.call("mark_add", passage=key, start=0, end=100000)["ok"]
    state = g.get_state()
    g.reset_engine()
    g.load_state(state)
    g.load_state({"marks": {"presidents-sample": {key: [[20, 25], ["a", 1]], "no/passage": [[0, 1]]}}})
    assert g.get_state()["marks"] == {"presidents-sample": {key: [[0, 9], [20, 25]]}}
    assert p.call("mark_remove", passage=key, n=0)["view"]["marks"] == {key: [[20, 25]]}


def test_the_jump_list_names_sets_and_only_found_moments_and_people(p):
    before = p.call("index")["index"]
    assert [e["kind"] for e in before] == ["set"] * len(p.m.SET_ORDER)
    p.solve()
    after = p.call("index")["index"]
    learned = p.m._prog("presidents-sample")["learned"]
    assert {e["id"] for e in after if e["kind"] == "event"} == set(learned)
    assert any(e["kind"] == "person" for e in after)


def test_bookmarks_toggle_list_their_set_and_survive_the_save(p):
    g = p.m
    event = p.puzzle().answer[0]
    claim = next(iter(g.SETS["presidents-sample"].claims))
    row = p.call("pin", id=event)["view"]["pins"][0]
    assert row["set_title"].startswith("American") and row["date_label"] is None
    p.call("pin", id=claim)
    assert not p.call("pin", id="nothing")["ok"]
    state = g.get_state()
    g.reset_engine()
    g.load_state(state)
    g.load_state({"pins": state["pins"] + [{"set": "x", "id": "y"}, {"set": "presidents-sample", "id": 4}, "z"]})
    assert g.get_state()["pins"] == state["pins"]
    assert [r["id"] for r in p.call("pin", id=event)["view"]["pins"]] == [claim]
