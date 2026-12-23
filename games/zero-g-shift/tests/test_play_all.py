"""Every authored bay can be played from the page's own actions: the stored line clears it at par, in the real engine entry point."""

import json

import pytest

import bays
import game


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


@pytest.fixture(autouse=True)
def fresh():
    game.game.__init__()


@pytest.mark.parametrize("bid", [b.id for b in bays.ALL_BAYS])
def test_the_stored_line_clears_the_bay_through_the_real_actions_at_par(bid):
    b = bays.BY_ID[bid]
    call(action="pick", bay=bid)
    v = None
    for d in b.line:
        v = call(action="thrust", d=d)
        assert v["ok"], v["message"]
    assert v["verdict"]["kind"] == "cleared" and v["verdict"]["medal"] == "par" and v["bay"]["best"] == b.par and v["bay"]["clear_now"]


def test_clearing_all_of_them_gives_the_full_manifest_and_the_totals():
    for b in bays.ALL_BAYS:
        call(action="pick", bay=b.id)
        for d in b.line:
            call(action="thrust", d=d)
    v = call(action="open")
    assert v["totals"] == {"bays": len(bays.ALL_BAYS), "cleared": len(bays.ALL_BAYS), "par": len(bays.ALL_BAYS), "decks": len(bays.DECK_LIST), "decks_done": len(bays.DECK_LIST)}
    assert v["manifest"]["text"].startswith("%d of %d bays delivered" % (len(bays.ALL_BAYS), len(bays.ALL_BAYS)))
    assert call(action="next")["ok"] is False


def test_a_whole_save_with_every_bay_cleared_round_trips():
    for b in bays.ALL_BAYS:
        call(action="pick", bay=b.id)
        for d in b.line:
            call(action="thrust", d=d)
    state = json.loads(json.dumps(game.get_state()))
    game.game.__init__()
    game.load_state(state)
    assert game.get_state() == state and call(action="open")["totals"]["cleared"] == len(bays.ALL_BAYS)
