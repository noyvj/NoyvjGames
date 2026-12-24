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
