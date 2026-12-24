"""Every slip can be filed in any order through the same requests the page sends, and filing them all reaches the end of the stacks."""

import game
import slips
from helpers import call, file, new_game


def test_thirty_six_slips_six_on_each_of_six_shelves():
    assert slips.TOTAL == 36 and len(set(slips.IDS)) == 36
    assert [len(slips.on_shelf(n)) for n in range(1, 7)] == [6] * 6
    assert len({s["title"] for s in slips.ALL}) == 36 and len({s["note"] for s in slips.ALL}) == 36


def test_every_slip_is_open_from_the_start():
    new_game()
    for slip_id in reversed(slips.IDS):
        assert call("slip", id=slip_id)["current"] == slip_id


def test_filing_all_thirty_six_backwards():
    new_game()
    for n, slip_id in enumerate(reversed(slips.IDS), 1):
        view = file(slip_id)
        assert view["verdict"]["kind"] == "filed" and view["totals"]["filed"] == n, slip_id
    assert view["totals"]["percent"] == 100 and view["totals"]["clauses"] == 20 and view["totals"]["tables"] == 7
    assert all(d["filed"] for shelf in view["stacks"] for d in shelf["drawers"])
    assert not call("next")["ok"]
    assert game.game.record["clean"] == list(slips.IDS) == game.game.record["tidy"]
