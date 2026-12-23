"""Chapters 4 and 5 (Giants and Far Shore): the content, the scenes and the atlas that grew with them."""

import bodies
import bodies_data as D
import atlas
import missions
import orbit
import pytest

NEW = [m["id"] for m in missions.ALL if m["chapter"] >= 4]
AU = D.AU_KM


def test_chapters_four_and_five_hold_fourteen_missions_in_two_chapters_of_seven():
    assert [c["name"] for c in missions.CHAPTERS[3:]] == ["Giants", "Far Shore"]
    assert len(NEW) == 14 and [len(c["missions"]) for c in missions.CHAPTERS[3:]] == [7, 7]


def test_the_four_big_moons_titan_and_triton_each_have_a_mission_and_an_atlas_column():
    dests = {m["dest"] for m in missions.ALL}
    assert {"jupiter", "io", "europa", "ganymede", "callisto", "saturn", "titan", "uranus", "triton"} <= dests
    assert dests <= set(atlas.DESTS) and set(atlas.DESTS) == set(atlas.WIKI)


@pytest.mark.parametrize("dest", sorted(atlas.DESTS))
def test_every_destination_has_a_card_of_dated_numbers_and_a_source(dest):
    lines, source = atlas.card(dest)
    assert lines and all(t and x for t, x in lines) and D.READ in source


def test_triton_goes_the_wrong_way_and_its_card_says_so_and_the_other_moons_cards_have_a_real_sphere_of_influence():
    lines = dict(atlas.card("triton")[0])
    assert "wrong way" in lines["Direction"] and "sphere of influence" in lines["In the game"]
    assert "rendezvous" in dict(atlas.card("phobos")[0])["In the game"] and "sphere of influence" in dict(atlas.card("titan")[0])["In the game"]


def test_the_planet_trips_use_one_day_steps_and_stay_inside_the_time_allowed():
    for mid in ("c4m1", "c4m2", "c5m1", "c5m2", "c5m5"):
        m = missions.BY_ID[mid]
        assert m["scene"]["unit"] == "d1" and m["scene"]["dt"] == 86400.0
        sc = orbit.make_scene(m["scene"])
        r = orbit.fly(sc, m["ref"], m["goal"], record=False)
        assert r["ended"] == "success" and r["k_end"] < m["steps"] - 100, mid          # the goal is met well before the time runs out


@pytest.mark.parametrize("mid, target", [("c4m1", "jupiter"), ("c5m1", "saturn"), ("c5m5", "uranus")])
def test_a_flyby_of_an_outer_planet_costs_about_a_hohmann_transfer(mid, target):
    """The only honest way to reach the giants cheaply is the transfer ellipse, so the stored plan must cost within one percent of it."""
    d1 = orbit.hohmann(D.GM_SUN, AU, D.PLANETS[target][2] * AU)[0]
    assert abs(missions.BY_ID[mid]["cost"] - d1) / d1 < 0.01


def test_the_moon_missions_depart_in_the_window_the_start_angles_were_set_for():
    for mid in NEW:
        m = missions.BY_ID[mid]
        if m["scene"]["central"] != "sun":
            assert 90 <= m["ref"]["burns"][0]["t"] <= 140, mid


def test_the_triton_missions_use_a_clockwise_moon_and_a_clockwise_or_anticlockwise_probe():
    assert missions.BY_ID["c5m6"]["scene"]["start"]["orbit"]["dir"] == -1 and missions.BY_ID["c5m7"]["scene"]["start"]["orbit"]["dir"] == 1
    for mid in ("c5m6", "c5m7"):
        sc = orbit.make_scene(missions.BY_ID[mid]["scene"])
        assert sc["by_id"]["triton"]["n"] < 0
    assert missions.BY_ID["c5m7"]["cost"] > 8 * missions.BY_ID["c5m6"]["cost"]        # the head-on meeting is by far the biggest brake


def test_the_clockwise_europa_orbit_really_is_clockwise_and_the_ordinary_one_would_not_do():
    m = missions.BY_ID["c4m7"]
    sc = orbit.make_scene(m["scene"])
    r = orbit.fly(sc, m["ref"], m["goal"], record=False)
    assert [p["sense"] for p in r["passes"] if p.get("captured")] == [-1]
    prograde = dict(m["goal"], sense="pro")
    assert orbit.fly(sc, m["ref"], prograde, record=False)["ended"] != "success"


def test_the_moons_spheres_of_influence_are_real_sizes_from_the_sources():
    assert 7000 < bodies.moon("io")["soi"] < 9000 and 23000 < bodies.moon("ganymede")["soi"] < 26000 and 11000 < bodies.moon("triton")["soi"] < 13000
