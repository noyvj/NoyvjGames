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
