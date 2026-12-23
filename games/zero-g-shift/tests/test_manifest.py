"""The Cargo Manifest: a ship cutaway with one cell per bay, every state also said in words, and nothing locked."""

import json
import re
import xml.dom.minidom

import bays
import game
import manifest


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def play(bay_id, line):
    call(action="pick", bay=bay_id)
    for d in line:
        assert call(action="thrust", d=d)["ok"]


def test_a_fresh_manifest_shows_every_bay_undelivered_and_open():
    game.game.__init__()
    m = call(action="open")["manifest"]
    xml.dom.minidom.parseString(m["svg"])
    assert m["svg"].count('<g class="zg-node') == len(bays.ALL_BAYS)
    assert "zg-node delivered" not in m["svg"]
    assert m["text"] == "0 of %d bays delivered, 0 par medals." % len(bays.ALL_BAYS) and m["delivered"] == 0 and m["par"] == 0
    assert [r["of"] for r in m["rows"]] == [8] * len(bays.DECK_LIST)
    assert 'tabindex="0" role="button"' in m["svg"] and "Locked" not in m["svg"] and "locked" not in m["svg"]


def test_every_cell_has_a_words_label_with_deck_bay_and_state():
    game.game.__init__()
    svg = call(action="open")["manifest"]["svg"]
    labels = re.findall(r'aria-label="([^"]+)"', svg)
    assert len(labels) == len(bays.ALL_BAYS) + 1                          # the ship itself plus one per bay
    assert "Deck 1, bay 1, First Pallet: not delivered, par 4" in labels
    assert all(re.match(r"(Deck \d, bay \d, .+: (not delivered, par \d+|delivered in \d+ moves, .+ medal))|Cargo manifest", t) for t in labels)


def test_a_delivered_bay_is_ticked_and_a_par_bay_has_a_ring_and_a_p_and_the_current_bay_is_marked():
    game.game.__init__()
    play("first-pallet", bays.BY_ID["first-pallet"].line)
    m = call(action="open")["manifest"]
    assert m["delivered"] == 1 and m["par"] == 1 and m["rows"][0]["delivered"] == 1 and m["rows"][0]["par"] == 1
    assert m["svg"].count("zg-node-tick") == 1 and m["svg"].count("zg-node-ring") == 1 and ">P</text>" in m["svg"]
    assert "Deck 1, bay 1, First Pallet: delivered in 4 moves, Par medal" in m["svg"]
    assert m["svg"].count(" current") == 1 and 'class="zg-node delivered par current"' in m["svg"]
    call(action="pick", bay="dock-lane")
    assert 'class="zg-node delivered par"' in call(action="open")["manifest"]["svg"] and 'class="zg-node current"' in call(action="open")["manifest"]["svg"]


def test_a_slower_delivery_shows_its_medal_in_words_without_a_ring():
    game.game.__init__()
    b = bays.BY_ID["first-pallet"]
    game.game.cleared["first-pallet"] = b.par + 2
    m = call(action="open")["manifest"]
    assert "delivered in 6 moves, Par + 3 medal" in m["svg"] and "zg-node-ring" not in m["svg"] and ">+</text>" in m["svg"]


def test_the_view_decks_and_the_manifest_agree():
    game.game.__init__()
    play("first-pallet", bays.BY_ID["first-pallet"].line)
    v = call(action="open")
    assert sum(d["cleared"] for d in v["decks"]) == v["manifest"]["delivered"] == v["totals"]["cleared"]
    assert sum(d["par"] for d in v["decks"]) == v["manifest"]["par"] == v["totals"]["par"]
    assert manifest.view({}, "first-pallet")["of"] == len(bays.ALL_BAYS)
