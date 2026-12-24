from engine import CHARGE, FIRED, HULL, ID, OFF, Fight


def ring(*ids):
    ids = list(ids)
    return ids + ["shield"] * (6 - len(ids)) if len(ids) < 6 else ids


def fight(*ids, enemy="picket", **kw):
    return Fight(ring(*ids), enemy, **kw)


def test_top_fires_then_the_ring_turns():
    f = fight("laser", "coolant", "repair")
    f.fire()
    assert f.enemy_hp == 25 and f.turn == 1
    assert [s[ID] for s in f.ring][:2] == ["coolant", "repair"]
    assert f.ring[-1][ID] == "laser" and f.ring[-1][FIRED]


def test_overclock_fires_twice_and_heats():
    f = fight("laser")
    f.fire(True)
    assert f.enemy_hp == 20
    assert f.peak_heat == 4 and f.heat == 3          # +4, then 1 falls
    assert f.overclocks == 1


def test_coolant_neighbour_makes_overclock_cheaper():
    f = fight("laser", "coolant")
    assert f.overclock_heat() == 3
    g = fight("laser", "shield", "coolant")
    assert g.overclock_heat() == 4
    h = Fight(["laser", "shield", "shield", "shield", "shield", "coolant"], "picket")
    assert h.overclock_heat() == 3                   # the ring wraps


def test_amp_boosts_the_module_after_it():
    f = Fight(["laser", "shield", "shield", "shield", "shield", "amplifier"], "picket")
    assert f.amplified(0)
    f.fire()
    assert f.enemy_hp == 30 - 8                      # 5 and a half again, rounded up


def test_shield_soaks_and_halves():
    f = fight("shield")
    f.fire()                                         # +8 shield, picket hits for 6
    assert f.hull == HULL["normal"] and f.shield == 1


def test_attack_hurts_the_hull():
    f = fight("laser", "laser")
    f.fire()
    assert f.hull == HULL["normal"] - 6


def test_meltdown_costs_hull_and_takes_two_modules_offline():
    f = fight("laser", "laser", "laser", "laser", "laser", "laser", enemy="hauler")
    f.heat = 9
    log = []
    f.fire(True, log)
    assert f.meltdowns == 1 and any(e[0] == "meltdown" for e in log)
    assert f.heat == 4                               # reset to 5, then 1 falls
    assert [s[OFF] for s in f.ring][:2] == [True, True]
    hp = f.enemy_hp
    log = []
    f.fire(False, log)                               # an offline module does nothing, once
    assert f.enemy_hp == hp and log[0][0] == "offline"
    assert not f.ring[-1][OFF]


def test_heat_of_exactly_ten_is_safe():
    f = fight("laser")
    f.heat = 6
    f.fire(True)
    assert f.meltdowns == 0 and f.peak_heat == 10


def test_meltdown_alone_never_ends_a_fight():
    f = fight("laser", enemy="hauler")
    f.hull, f.heat = 3, 10
    f.fire(True)
    assert f.hull == 1 and f.outcome == ""


def test_swaps_are_limited_and_wrap():
    f = fight("laser", "coolant", "repair", "amplifier", "shield", "missile")
    assert f.swap(5)
    assert f.ring[0][ID] == "missile" and f.ring[5][ID] == "laser"
    assert f.swap(0)
    assert not f.swap(1), "only two swaps a turn"
    f.fire()
    assert f.swaps_used == 0 and f.swap(1)


def test_missile_pierces_armour_and_laser_does_not():
    f = fight("laser", enemy="hauler")
    f.fire()
    assert f.enemy_hp == 34 - 3
    g = fight("missile", enemy="hauler")
    g.fire()
    assert g.enemy_hp == 34 - 9 and g.heat == 0      # 1 self heat, then 1 falls


def test_capacitor_charges_while_it_waits():
    f = fight("shield", "shield", "shield", "capacitor")
    for _ in range(3):
        f.fire()
    assert f.ring[0][ID] == "capacitor" and f.ring[0][CHARGE] == 3
    hp = f.enemy_hp
    f.fire()
    assert hp - f.enemy_hp == 6 and f.ring[-1][CHARGE] == 0


def test_lance_uses_your_heat():
    f = fight("lance")
    f.heat = 5
    f.fire()
    assert f.enemy_hp == 30 - 8


def test_scanner_marks_and_mirror_repeats():
    f = fight("scanner", "laser", "mirror")
    f.fire()
    f.fire()
    assert f.mark == 2 and f.enemy_hp == 30 - 7
    f.fire()
    assert f.enemy_hp == 30 - 14                     # the mirror repeats the laser


def test_mirror_after_an_overclock_copies_one_firing():
    f = fight("laser", "mirror")
    f.fire(True)
    f.fire()
    assert f.enemy_hp == 30 - 15


def test_radiator_vents_heat_into_damage_and_cools():
    f = fight("radiator")
    f.heat = 6
    f.fire()
    assert f.enemy_hp == 30 - 8 and f.heat == 0      # 4 vented, then 2 fall


def test_decoy_cancels_the_next_action():
    f = fight("decoy")
    log = []
    f.fire(False, log)
    assert f.hull == f.hull_max and any(e[0] == "decoyed" for e in log)


def test_jam_takes_a_module_offline_before_it_arrives():
    f = fight("laser", "laser", "laser", enemy="jammer")
    f.fire()                                         # jam 2: the module two turns away
    assert [s[OFF] for s in f.ring] == [False, True, False, False, False, False]


def test_enemy_tricks():
    f = fight("shield", "shield", "shield", enemy="tender")
    f.enemy_hp = 20
    f.fire()
    f.fire()
    assert f.enemy_hp == 26                          # second action is a self repair
    g = fight("shield", "laser", enemy="bulwark")
    g.fire()
    assert g.enemy_shield == 8
    g.fire()
    assert g.enemy_shield == 3 and g.enemy_hp == g.enemy_hp_max
    m = fight("shield", enemy="moth")
    m.fire()
    assert m.peak_heat == 4 and m.heat == 3


def test_winning_blow_stops_the_enemy():
    f = fight("laser")
    f.enemy_hp = 5
    f.fire()
    assert f.outcome == "won" and f.hull == f.hull_max
    f.fire()
    assert f.turn == 1 and not f.swap(0)


def test_losing_is_reported():
    f = fight("laser")
    f.hull = 4
    f.fire()
    assert f.outcome == "lost" and f.hull == 0


def test_difficulty_changes_only_hull_and_hit_strength():
    hard, easy = fight("laser", difficulty="hard"), fight("laser", difficulty="easy")
    assert hard.intents(3)[0] == ("attack", 7) and easy.intents(3)[0] == ("attack", 4)
    assert hard.enemy_hp == easy.enemy_hp and hard.hull_max < easy.hull_max


def test_same_moves_same_result():
    def play():
        f = fight("laser", "shield", "laser", "amplifier", "coolant", "repair", enemy="warden")
        for turn in range(12):
            f.swap(turn % 6)
            f.fire(turn % 3 == 0)
        return f.to_data()

    assert play() == play()


def test_round_trip_and_bad_data():
    f = fight("capacitor", "laser", enemy="rig")
    f.fire()
    assert Fight.from_data(f.to_data()).to_data() == f.to_data()
    bad = f.to_data()
    bad["enemy"] = "nobody"
    assert Fight.from_data(bad) is None
    assert Fight.from_data({"ring": 3}) is None
    worse = f.to_data()
    worse["heat"] = "hot"
    assert Fight.from_data(worse) is None
