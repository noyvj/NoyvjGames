"""The curve, the day plan and one lived day."""

import curve
import schedule
import sim

DAY = [["sleep", 1380, 480], ["meal", 450, 45], ["walk", 495, 30], ["work", 540, 240], ["meal", 780, 45], ["work", 870, 240],
       ["friends", 1110, 120], ["meal", 1245, 45], ["hobby", 1290, 90]]


def day(plan=DAY):
    return schedule.compose(plan, [])[0]


def run(body, times, plan=DAY, **kw):
    report = None
    for _ in range(times):
        body, report = sim.simulate(body, day(plan), **kw)
    return body, report


def test_the_curve_is_periodic_and_moves_with_the_phase():
    assert curve.alertness(3) == curve.alertness(27)
    assert curve.alertness(10.5) > curve.alertness(3) + 30
    assert curve.alertness(10.5) > curve.alertness(14) < curve.alertness(17)
    assert abs(curve.alertness(12.5, phase=2) - curve.alertness(10.5)) < 1e-9
    assert all(0 <= curve.alertness(h / 4.0, 0, r) <= 100 for h in range(96) for r in (0, 50, 100))


def test_rhythm_makes_peaks_taller():
    assert curve.alertness(10.5, rhythm=100) > curve.alertness(10.5, rhythm=50) > 50
    assert curve.multiplier(50) == 1.0 and curve.multiplier(100) == 1.5 and curve.multiplier(0) == 1.0


def test_entrainment_is_capped_and_converges():
    shift = 0
    assert curve.entrain(shift, [690]) == 30
    for _ in range(20):
        shift = curve.entrain(shift, [690])
    assert shift == 240
    assert curve.entrain(0, []) == 0
    assert curve.mean_time([1430, 10]) == 0


def test_repeating_a_day_builds_rhythm_quickly():
    body, report = run(sim.new_body(), 4)
    assert body["rhythm"] >= 90 and body["streak"] >= 3 and body["debt"] == 0
    assert report["stars"] == 3 and report["output"] > 30 and report["goodwill"] > 0


def test_short_sleep_builds_tiredness_and_long_sleep_clears_it():
    short = [["sleep", 60, 240]] + [b for b in DAY if b[0] not in ("sleep", "hobby")]
    body, _r = run(sim.new_body(), 3, short)
    assert body["debt"] > 6 and sim.ceiling(body) < 85
    rested, _r = run(body, 8, [["sleep", 1320, 600]] + DAY[1:-1])
    assert rested["debt"] == 0


def test_meters_stay_in_range_even_with_an_awful_day():
    body = sim.new_body()
    for _ in range(12):
        body, report = sim.simulate(body, day([["work", 0, 600], ["work", 600, 600]]))
        assert all(0 <= body[k] <= 100 for k in ("energy", "mood", "focus", "rhythm"))
        assert 0 <= body["debt"] <= sim.DEBT_CAP
    assert report["rough"] and report["stars"] == 1


def test_doomscrolling_is_counted_and_reset():
    body, _r = run(sim.new_body(), 3, DAY[:-1] + [["scroll", 1290, 60]])
    assert body["scrolls"] == 3
    assert run(body, 1)[0]["scrolls"] == 0


def test_easy_bars_are_kinder_than_hard():
    assert sim.stars_for(60, "easy") == 3 and sim.stars_for(60, "normal") == 2 and sim.stars_for(60, "hard") == 1


def test_the_plan_refuses_overlaps_and_wraps_midnight():
    assert schedule.clash(DAY, ["rest", 0, 60])[0] == "sleep"
    assert schedule.clash([["sleep", 1380, 480]], ["rest", 420, 60]) is None
    assert schedule.free_start([["sleep", 1380, 480]], 60) == 420
    assert schedule.clean_plan(DAY + [["work", 540, 60], ["nope", 0, 60], ["rest", 7, 60], "x"]) == DAY
    composed, hidden = schedule.compose(DAY, [("work", 540, 480, "Office")])
    assert len(hidden) == 3 and sum(1 for b in composed if b["i"] == -1) == 1
