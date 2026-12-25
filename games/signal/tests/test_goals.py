"""R4-PU-3: three standing goals, in any order, worked out from what is already saved."""


def goals(g):
    return {x["id"]: x for x in g.call("view")["view"]["goals"]}


def test_a_new_player_sees_three_open_goals(g):
    g.call("boot")
    found = goals(g)
    assert list(found) == ["hard_par", "album_pages", "archive_weeks"]
    assert all(x["have"] == 0 and not x["done"] for x in found.values())
    assert [x["need"] for x in found.values()] == [10, 6, 3]


def test_a_hard_solve_at_par_counts(g):
    g.call("boot")
    g.call("open", date=g.set_day(0), mode="hard")
    g.win_current()
    assert goals(g)["hard_par"]["have"] == 1
    g.call("open", date=g.set_day(0), mode="easy")
    g.win_current()
    assert goals(g)["hard_par"]["have"] == 1          # easy does not count


def test_an_archive_week_needs_three_wins(g):
    g.set_day(30)
    g.call("boot")
    launch = g.m.parse_date(g.m.EPOCH)                # a Sunday, so the next week starts the day after
    import datetime
    for offset in (1, 2, 3):
        date = (launch + datetime.timedelta(days=offset)).isoformat()
        assert g.call("open", date=date, mode="easy")["ok"]
        g.win_current()
        if offset == 2:
            partial = goals(g)["archive_weeks"]
            assert partial["have"] == 0 and "2 of 3" in partial["note"]
    assert goals(g)["archive_weeks"]["have"] == 1


def test_counts_never_pass_what_is_needed(g):
    g.call("boot")
    for i in range(12):
        g.m.file_entry("P:P-H0000%X" % i, {"p": list(g.m.PATTERN_IDS), "won": True, "par": True, "mode": "hard"})
    found = goals(g)
    assert found["hard_par"]["have"] == 10 and found["hard_par"]["done"]
    assert found["album_pages"]["have"] == 6 and found["album_pages"]["done"]
