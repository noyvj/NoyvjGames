"""The rules, one quirk at a time, on tiny hand-made networks."""

import sim


def make(stations, lanes, parcels, tank=20, cap=3):
    return {"stations": stations, "lanes": [[a, b, c, False] for a, b, c in lanes], "home": stations[0], "tank": tank, "cap": cap,
            "parcels": [{"id": i, "from": f, "to": t, "name": "item %d" % i, "tag": tag} for i, (f, t, tag) in enumerate(parcels)]}


def chain(stations, **kw):
    """Stations joined in a line, one fuel a hop."""
    return make(stations, [(a, b, 1) for a, b in zip(stations, stations[1:])], **kw)


def test_the_chute_hands_over_only_from_the_top():
    rnd = chain(["harbour", "tansy", "merrow"], parcels=[("harbour", "tansy", ""), ("harbour", "merrow", "")])
    frames, tug = sim.run(rnd, [("harbour", [0, 1]), ("tansy", []), ("merrow", [])])
    assert frames[1]["delivered"] == [] and tug.done == {1}, "item 0 is buried at Tansy"
    assert "buried" in sim.why_left(rnd, [("harbour", [0, 1]), ("tansy", []), ("merrow", [])], frames, 0)
    _frames, tug = sim.run(rnd, [("harbour", [1, 0]), ("tansy", []), ("merrow", [])])
    assert tug.done == {0, 1}


def test_room_and_fuel_are_limits():
    rnd = chain(["harbour", "tansy"], parcels=[("harbour", "tansy", ""), ("harbour", "tansy", "")], cap=1)
    frames, tug = sim.run(rnd, [("harbour", [0, 1]), ("tansy", [])])
    assert tug.done == {0} and "chute was full" in sim.why_left(rnd, [("harbour", [0, 1]), ("tansy", [])], frames, 1)
    dry = dict(rnd, tank=0)
    frames, tug = sim.run(dry, [("harbour", [0]), ("tansy", [])])
    assert frames[-1]["fail"][0] == "fuel" and tug.here == "harbour" and tug.hop == 0
    frames, _tug = sim.run(rnd, [("harbour", []), ("merrow", [])])
    assert frames[-1]["fail"][0] == "lane"


def test_a_depot_fills_the_tank():
    rnd = chain(["harbour", "cinder", "tansy"], parcels=[("harbour", "tansy", "")], tank=1)
    _frames, tug = sim.run(rnd, [("harbour", [0]), ("cinder", []), ("tansy", [])])
    assert tug.done == {0} and tug.spent == 2


def test_a_shutter_opens_on_even_hops_only():
    rnd = make(["harbour", "tansy", "blink"], [("harbour", "blink", 1), ("harbour", "tansy", 1), ("tansy", "blink", 1)],
               [("harbour", "blink", "")])
    stops = [("harbour", [0]), ("blink", [])]
    frames, tug = sim.run(rnd, stops)
    assert not tug.done and "shutter" in frames[-1]["shut"] and "shut when you came" in sim.why_left(rnd, stops, frames, 0)
    _frames, tug = sim.run(rnd, [("harbour", [0]), ("tansy", []), ("blink", [])])
    assert tug.done == {0}


def test_a_drum_turns_the_chute_over_and_a_crane_loads_to_the_bottom():
    rnd = chain(["harbour", "tumble", "tansy"], parcels=[("harbour", "tansy", ""), ("harbour", "merrow", "")])
    frames, tug = sim.run(rnd, [("harbour", [0, 1]), ("tumble", []), ("tansy", [])])
    assert frames[1]["hold"] == [1, 0] and tug.done == {0}
    rnd = chain(["harbour", "hoist", "tansy"], parcels=[("harbour", "tansy", ""), ("hoist", "merrow", "")])
    frames, tug = sim.run(rnd, [("harbour", [0]), ("hoist", [1]), ("tansy", [])])
    assert frames[1]["hold"] == [1, 0] and tug.done == {0}


def test_a_quiet_station_shuts_for_loud_parcels():
    rnd = chain(["harbour", "hush", "tansy"], parcels=[("harbour", "tansy", "loud"), ("harbour", "hush", "")])
    frames, tug = sim.run(rnd, [("harbour", [1, 0]), ("hush", []), ("tansy", [])])
    assert "loud" in frames[1]["shut"] and tug.done == {0}


def test_a_toll_post_burns_fuel_for_each_parcel():
    rnd = chain(["harbour", "ledger"], parcels=[("harbour", "ledger", ""), ("harbour", "ledger", "")], tank=10)
    _frames, tug = sim.run(rnd, [("harbour", [0, 1]), ("ledger", [])])
    assert tug.spent == 3 and tug.fuel == 7
    frames, _tug = sim.run(dict(rnd, tank=2), [("harbour", [0, 1]), ("ledger", [])])
    assert frames[-1]["fail"][0] == "fuel"


def test_cold_parcels_spoil_unless_an_ice_house_is_passed():
    names = ["harbour", "tansy", "cowslip", "merrow", "quill", "larkspur"]
    rnd = chain(names, parcels=[("harbour", "larkspur", "cold")])
    frames, _tug = sim.run(rnd, [(n, [0] if n == "harbour" else []) for n in names])
    assert frames[-1]["fail"][0] == "spoiled" and frames[-1]["index"] == sim.SPOIL_AFTER + 1
    names = ["harbour", "tansy", "cowslip", "frost", "quill", "larkspur"]
    rnd = chain(names, parcels=[("harbour", "larkspur", "cold")])
    _frames, tug = sim.run(rnd, [(n, [0] if n == "harbour" else []) for n in names])
    assert tug.done == {0}


def test_a_hoarder_releases_only_after_receiving():
    rnd = chain(["harbour", "magpie", "tansy"], parcels=[("harbour", "magpie", ""), ("magpie", "tansy", "")])
    stops = [("harbour", []), ("magpie", [1]), ("tansy", [])]
    frames, tug = sim.run(rnd, stops)
    assert not tug.done and "nothing had arrived" in sim.why_left(rnd, stops, frames, 1)
    _frames, tug = sim.run(rnd, [("harbour", [0]), ("magpie", [1]), ("tansy", [])])
    assert tug.done == {0, 1}, "handing over and picking up happen on the same call"


def test_one_way_lanes_only_go_one_way():
    rnd = chain(["harbour", "tansy"], parcels=[("harbour", "tansy", "")])
    rnd["lanes"][0][3] = True
    assert sim.lane_cost(rnd, "harbour", "tansy") == 1 and sim.lane_cost(rnd, "tansy", "harbour") is None
    assert sim.neighbours(rnd, "tansy") == []
