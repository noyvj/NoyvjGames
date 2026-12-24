"""Milestone 4: the engine behind the board: building, selling, sending a wave, the replay log and the forecast the player reads."""

import json

import content
import game
import hedge
import run as run_mod
from helpers import ask, best_pad, defend, fresh


def test_the_first_view_draws_a_whole_garden():
    view = ask(fresh(), action="open")
    board = view["board"]
    assert len(board["cells"]) == board["size"] ** 2 and set(board["cells"]) <= set("#.bwPGT")
    assert board["cells"].count("T") == 1 and board["cells"].count("P") == len(view["pads"]) and board["cells"].count("G") == len(board["gates"])
    assert board["budding"] == board["cells"].count("b") and board["withering"] == board["cells"].count("w")
    assert board["routes"] and board["gates"][0]["length"] == len(board["routes"][0]) - 1
    assert len({p["letter"] for p in view["pads"]}) == len(view["pads"])
    assert view["run"] == {"mode": "endless", "seed": "LASTLINE-START", "wave": 1, "gold": 150, "lives": 20, "max_lives": 20, "over": None, "built": 0,
                           "survived": 0, "difficulty": "normal"}
    assert any("Plinth A" in line for line in view["words"]) and view["wave"]["number"] == 1


def test_building_costs_gold_and_selling_before_the_wave_gives_it_all_back():
    g = fresh()
    pad = best_pad(ask(g, action="open"))["cell"]
    view = ask(g, action="build", pad=pad, kind="thorn")
    assert view["ok"] and view["run"]["gold"] == 100 and view["run"]["built"] == 1
    assert not ask(g, action="build", pad=pad, kind="thorn")["ok"]
    view = ask(g, action="sell", pad=pad)
    assert view["ok"] and view["run"]["gold"] == 150 and view["run"]["built"] == 0


def test_after_a_wave_selling_gives_back_only_part():
    g = fresh()
    pad = best_pad(ask(g, action="open"))["cell"]
    ask(g, action="build", pad=pad, kind="thorn")
    gold = ask(g, action="send")["run"]["gold"]
    assert ask(g, action="sell", pad=pad)["run"]["gold"] == gold + 50 * run_mod.SELL_PERCENT // 100


def test_bad_requests_change_nothing():
    g = fresh()
    view = ask(g, action="open")
    pad = view["pads"][0]["cell"]
    for request in ({"action": "build", "pad": -1, "kind": "thorn"}, {"action": "build", "pad": pad, "kind": "cannon"}, {"action": "build", "pad": True, "kind": "thorn"},
                    {"action": "upgrade", "pad": pad}, {"action": "sell", "pad": pad}, {"action": "nothing"}, {"action": "new", "code": "nope!"}):
        assert not ask(g, **request)["ok"], request
    after = ask(g, action="open")
    assert after["run"] == view["run"] and after["board"] == view["board"]
    assert "error" in json.loads(game.handle("[1]")) and "error" in json.loads(game.handle("{"))


def test_sending_walks_the_maze_the_forecast_showed():
    g = fresh()
    before = ask(g, action="open")
    reply = ask(g, action="send")
    replay = reply["replay"]
    assert replay["routes"] == before["board"]["routes"] and replay["wave"] == 1
    assert reply["run"]["wave"] == 2 and replay["lives"] == 20 and replay["gold"] == 150
    walked = replay["cells"]
    for i, code in enumerate(before["board"]["cells"]):
        if code == "b":
            assert walked[i] == "#"
        elif code == "w":
            assert walked[i] == "."
        else:
            assert walked[i] == code
    assert replay["frames"] and len(replay["kinds"]) == reply["last"]["kills"] + reply["last"]["leaked"]
    assert "Wave 1" in reply["message"]


def test_the_same_choices_give_the_same_game():
    a, b = fresh(), fresh()
    for _ in range(4):
        for g in (a, b):
            defend(g)
        ra, rb = ask(a, action="send"), ask(b, action="send")
        assert ra == rb
        if ra["run"]["over"]:
            break


def test_undefended_the_line_falls_and_nothing_more_happens():
    g = fresh()
    for _ in range(40):
        view = ask(g, action="send")
        if view["run"]["over"]:
            break
    assert view["run"]["over"] == "lost" and view["run"]["lives"] == 0 and view["wave"] is None
    assert not ask(g, action="send")["ok"] and not ask(g, action="build", pad=view["pads"][0]["cell"], kind="thorn")["ok"]
    assert view["board"]["routes"] == []


def test_a_code_grows_the_same_garden_and_a_new_run_a_new_code():
    a = ask(fresh(), action="new", code=" lastline k7f2q ")
    b = ask(fresh(), action="new", code="LASTLINE-K7F2Q")
    assert a["run"]["seed"] == "LASTLINE-K7F2Q" and a["board"] == b["board"]
    c = ask(fresh(), action="new")
    assert c["run"]["seed"].startswith("LASTLINE-") and c["run"]["gold"] == 150


def test_the_forecast_words_match_the_engine():
    g = fresh()
    view = ask(g, action="open")
    fore = g.run.forecast()
    assert view["board"]["budding"] == len(fore["budding"]) and view["board"]["withering"] == len(fore["withering"])
    assert fore["now"] == hedge.state(g.run.maze, 0)
    assert any("%d hedge cells will grow" % len(fore["budding"]) in line for line in view["words"])
    assert set(content.TOWERS) == {s["id"] for s in view["shop"]}


def test_peek_reads_one_plinth_without_changing_the_run():
    g = fresh()
    view = ask(g, action="open")
    pad = best_pad(view)
    before = g.to_dict()
    look = ask(g, action="peek", pad=pad["cell"], kind="thorn")["peek"]
    assert len(look["cells"]) == pad["cover"]["thorn"] and look["hits"] > 0 and look["reach"] == pad["reach"]["thorn"]
    assert g.to_dict() == before and ask(g, action="open") == view
    assert ask(g, action="peek", pad=-1, kind="thorn")["peek"] is None and ask(g, action="peek", pad=pad["cell"], kind="cannon")["peek"] is None
    built = ask(g, action="build", pad=pad["cell"], kind="sling")
    assert next(p for p in built["pads"] if p["cell"] == pad["cell"])["tower"]["reach"] > 0
    assert ask(g, action="peek", pad=pad["cell"], kind="thorn")["peek"]["kind"] == "sling"


def test_upgrade_many_goes_as_far_as_the_gold_does_cheapest_first():
    g = fresh()
    view = ask(g, action="open")
    pads = sorted(view["pads"], key=lambda p: -p["cover"]["thorn"])[:2]
    for p in pads:
        ask(g, action="build", pad=p["cell"], kind="thorn")
    cells = [p["cell"] for p in pads]
    g.run.gold = g.run.upgrade_cost(cells[0])
    out = ask(g, action="upgrade_many", pads=cells + ["x", -4])
    assert out["ok"] and "1 of 2" in out["message"] and sorted(t[1] for t in g.run.towers.values()) == [1, 2]
    assert not ask(g, action="upgrade_many", pads=cells)["ok"] and g.meta.counts["upgraded"] == 1
    assert not ask(g, action="upgrade_many", pads=None)["ok"] and not ask(g, action="upgrade_many", pads=[])["ok"]


def test_wave_notes_hold_what_walked_and_what_is_coming():
    g = fresh()
    assert [r["wave"] for r in ask(g, action="open")["notes"]] == [1]
    ask(g, action="send")
    ask(g, action="send")
    notes = ask(g, action="open")["notes"]
    assert [r["wave"] for r in notes] == [3, 2, 1] and notes[0]["coming"]
    assert all(k["count"] is None for k in notes[0]["kinds"]) and all(k["count"] > 0 for r in notes[1:] for k in r["kinds"])
    level = ask(g, action="level", level="first-bed")["notes"]
    assert all(k["count"] > 0 for k in level[0]["kinds"])
