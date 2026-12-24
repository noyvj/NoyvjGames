"""Orbit Maths -- the Practice Pad: endless sheets for each stage, built from the answer outwards so every one is exact. The draws come from
shared/seed.py, so a seed and a sheet number always give the same sheet. No clock, no other randomness."""

from fractions import Fraction

import check
import seed
from sheets_base import num

GAME = "orbit-maths"
DEFAULT_SEED = "ORBITMATHS-22222"


def _text(value, places=2):
    return check.text_of(Fraction(value), places)


def _pad_ratio(r):
    fp, op = r.randint(2, 5), r.randint(2, 7)
    if op == fp:
        op += 1
    k = r.randint(3, 30)
    fuel = k * fp
    return dict(title="A new mix", ask="How much oxidiser goes in?", unit="kg", answer=str(k * op), places=0, expr="fuel / fp * op", page="ratio",
                givens=[("fp", "Fuel parts in the mix", str(fp), "parts"), ("op", "Oxidiser parts in the mix", str(op), "parts"),
                        ("fuel", "Fuel loaded", str(fuel), "kg")],
                method=["One part is %d / %d = %d kg." % (fuel, fp, k), "Oxidiser is %d parts." % op, "%d x %d = %d kg." % (op, k, k * op)],
                nudge="All three numbers.", first="Find the mass of one part from the fuel.", scene="tanks")


def _pad_bolts(r):
    per, c, n = r.randint(3, 12), r.randint(2, 6), r.randint(7, 20)
    return dict(title="More clamps", ask="How many bolts are needed for all the clamps to fit?", unit="bolts", answer=str(per * n), places=0,
                expr="b / c * n", page="proportion",
                givens=[("c", "Clamps counted", str(c), "clamps"), ("b", "Bolts they used", str(per * c), "bolts"), ("n", "Clamps to fit", str(n), "clamps")],
                method=["1 clamp uses %d / %d = %d bolts." % (per * c, c, per), "There are %d clamps." % n, "%d x %d = %d bolts." % (n, per, per * n)],
                nudge="All three numbers.", first="Work out the bolts for a single clamp.", scene="pad")


def _pad_percent(r):
    cap, pct = 100 * r.randint(2, 20), 5 * r.randint(2, 19)
    out = cap * pct // 100
    return dict(title="Another fill line", ask="How many litres go in?", unit="L", answer=str(out), places=0, expr="cap * lvl", page="percent",
                givens=[("cap", "Tank holds when brim full", str(cap), "L"), ("lvl", "Fill it to", str(pct), "%")],
                method=["1 percent of %d L is %s L." % (cap, _text(Fraction(cap, 100))), "You want %d percent." % pct,
                        "%d x %s = %d litres." % (pct, _text(Fraction(cap, 100)), out)],
                nudge="Both numbers.", first="Find 1 percent of the tank first.", scene="tanks")


def _lift_time(r):
    v, t = 5 * r.randint(2, 40), 5 * r.randint(4, 60)
    d = v * t
    return dict(title="Time to the marker", ask="How long does it take?", unit="s", answer=str(t), places=0, expr="d / v", page="time",
                givens=[("d", "Distance to the marker", str(d), "m"), ("v", "Speed", str(v), "m/s")],
                method=["Time = distance / speed.", "%d / %d = %d." % (d, v, t), "It takes %d seconds." % t],
                nudge="Both numbers.", first="Divide the distance by the speed.", scene="crawler")


def _lift_distance(r):
    v, t = 10 * r.randint(20, 40), 10 * r.randint(2, 30)
    km = _text(Fraction(v * t, 1000))
    return dict(title="How far up", ask="How high is it, in kilometres, to 1 decimal place?", unit="km", answer=km, places=1, expr="v * t", page="distance",
                givens=[("v", "Average climb speed", str(v), "m/s"), ("t", "Time since liftoff", str(t), "s")],
                reminders=["1 kilometre = 1000 metres"],
                method=["Distance = speed x time.", "%d x %d = %d metres." % (v, t, v * t), "That is %s km." % km],
                nudge="Both numbers.", first="Multiply speed by time, then change metres into kilometres.", scene="climb")


def _lift_units(r):
    k = r.randint(5, 200)
    kmh, ms = 36 * k, 10 * k
    return dict(title="Another readout", ask="What is that in metres per second?", unit="m/s", answer=str(ms), places=0, expr="v", page="speed-units",
                givens=[("v", "Speed on the board", str(kmh), "km/h")], reminders=["1 kilometre = 1000 metres", "1 hour = 3600 seconds"],
                method=["%d kilometres is %d metres." % (kmh, kmh * 1000), "An hour is 3600 seconds.", "%d / 3600 = %d metres per second." % (kmh * 1000, ms)],
                nudge="The one number.", first="Change kilometres to metres and hours to seconds.", scene="radio")


def _burn_fuel(r):
    rate, t = 50 * r.randint(2, 8), 20 * r.randint(2, 10)
    tonnes = rate * t // 1000
    return dict(title="Fuel for a burn", ask="How many tonnes of fuel does the burn use?", unit="t", answer=str(tonnes), places=0, expr="r * t",
                page="burn-rate", givens=[("r", "Fuel burned each second", str(rate), "kg/s"), ("t", "Burn time", str(t), "s")],
                reminders=["1 tonne = 1000 kilograms"],
                method=["Fuel = rate x time.", "%d x %d = %d kg." % (rate, t, rate * t), "That is %d tonnes." % tonnes],
                nudge="Both numbers.", first="Multiply the rate by the time.", scene="engine")


def _burn_time(r):
    rate, t = 50 * r.randint(2, 8), 10 * r.randint(5, 30)
    tank = _text(Fraction(rate * t, 1000))
    return dict(title="How long it lasts", ask="How many seconds can it burn?", unit="s", answer=str(t), places=0, expr="tank / r", page="burn-rate",
                givens=[("tank", "Fuel in the tank", tank, "t"), ("r", "Fuel burned each second", str(rate), "kg/s")],
                reminders=["1 tonne = 1000 kilograms"],
                method=["%s tonnes is %d kg." % (tank, rate * t), "Time = fuel / rate.", "%d / %d = %d seconds." % (rate * t, rate, t)],
                nudge="Both numbers.", first="Put the tank in kilograms, then divide by the rate.", scene="engine")


def _burn_ratio(r):
    empty, halves = 2 * r.randint(3, 12), r.randint(3, 8)
    full, ratio = empty * halves // 2, _text(Fraction(halves, 2), 1)
    return dict(title="Full against empty", ask="How many times heavier is the full rocket than the empty one, to 1 decimal place?", unit="",
                answer=ratio, places=1, expr="full / empty", page="mass-ratio",
                givens=[("full", "Mass when full", str(full), "t"), ("empty", "Mass when the fuel is gone", str(empty), "t")],
                method=["Mass ratio = full mass / empty mass.", "%d / %d." % (full, empty), "The full rocket is %s times heavier." % ratio],
                nudge="Both numbers.", first="Divide full by empty.", scene="scales")


def _orbit_period(r):
    v, t = r.randint(5, 9), 200 * r.randint(10, 30)
    p = v * t
    return dict(title="Another lap", ask="How many seconds does one lap take?", unit="s", answer=str(t), places=0, expr="p / v", page="orbit",
                givens=[("p", "Length of one lap", str(p), "km"), ("v", "Speed in orbit", str(v), "km/s")],
                method=["Time = distance / speed.", "%d / %d." % (p, v), "One lap takes %d seconds." % t],
                nudge="Both numbers.", first="Divide the lap length by the speed.", scene="orbit")


def _orbit_speed(r):
    v, t = r.randint(5, 9), 200 * r.randint(10, 30)
    p = v * t
    return dict(title="Speed from a lap", ask="What is the speed in orbit, in kilometres per second?", unit="km/s", answer=str(v), places=0, expr="p / t",
                page="orbit", givens=[("p", "Length of one lap", str(p), "km"), ("t", "Time for one lap", str(t), "s")],
                method=["Speed = distance / time.", "%d / %d." % (p, t), "The speed is %d kilometres per second." % v],
                nudge="Both numbers.", first="Divide the distance by the time.", scene="orbit")


def _orbit_average(r):
    mean, d1, d2 = r.randint(72, 84), r.randint(-3, 3), r.randint(-3, 3)
    values = [mean + d1, mean + d2, mean - d1 - d2]
    a, b, c = [_text(Fraction(v, 10), 1) for v in values]
    total = _text(Fraction(sum(values), 10), 1)
    out = _text(Fraction(mean, 10), 1)
    return dict(title="Three readings", ask="What is the average speed, to 1 decimal place?", unit="km/s", answer=out, places=1, expr="(a + b + c) / 3",
                page="average", givens=[("a", "First reading", a, "km/s"), ("b", "Second reading", b, "km/s"), ("c", "Third reading", c, "km/s")],
                method=["Add the three: %s + %s + %s = %s." % (a, b, c, total), "Divide by 3.", "%s / 3 = %s km per second." % (total, out)],
                nudge="All three readings.", first="Add them, then share by three.", scene="radio")


def _move_mix(r):
    op, k, t = r.randint(2, 4), r.randint(1, 3), 10 * r.randint(3, 12)
    rate = 100 * (1 + op) * k
    fuel = k * t // 10
    return dict(title="Fuel out of a mix", ask="How many tonnes of fuel (not oxidiser) does the burn use?", unit="t", answer=str(fuel), places=0,
                expr="r * t * fp / (fp + op)", page="two-steps",
                givens=[("r", "Mixture burned each second", str(rate), "kg/s"), ("t", "Burn time", str(t), "s"), ("fp", "Fuel parts in the mix", "1", "parts"),
                        ("op", "Oxidiser parts in the mix", str(op), "parts")],
                reminders=["1 tonne = 1000 kilograms"],
                method=["%d x %d = %d kg of mixture." % (rate, t, rate * t), "Fuel is 1 part of %d." % (op + 1),
                        "%d / %d = %d kg, which is %d tonnes." % (rate * t, op + 1, fuel * 1000, fuel)],
                nudge="The burn gives the whole, the mix gives the share.", first="Find the whole mass the burn uses.", scene="engine")


def _move_burn(r):
    a, s, rate = r.randint(2, 8), 10 * r.randint(2, 12), 10 * r.randint(2, 9)
    return dict(title="Speed for fuel", ask="How many kilograms of fuel does the burn use?", unit="kg", answer=str(s * rate), places=0, expr="dv / a * r",
                page="two-steps", givens=[("dv", "Extra speed needed", str(a * s), "m/s"), ("a", "Speed gained each second", str(a), "m/s2"),
                                          ("r", "Fuel burned each second", str(rate), "kg/s")],
                method=["Burn time = %d / %d = %d seconds." % (a * s, a, s), "Fuel = time x rate.", "%d x %d = %d kg." % (s, rate, s * rate)],
                nudge="The first two give the burn time.", first="Work out how long the burn lasts.", scene="engine")


def _move_catch(r):
    diff = r.choice([25, 40, 50, 100])
    gap = r.randint(2, 30)
    secs = gap * 1000 // diff
    return dict(title="Another catch-up", ask="How many seconds until Heron catches up?", unit="s", answer=str(secs), places=0, expr="gap / (us - them)",
                page="two-steps", givens=[("gap", "Distance to the target", str(gap), "km"), ("us", "Heron's speed", str(7600 + diff), "m/s"),
                                          ("them", "Target's speed", "7600", "m/s")], reminders=["1 kilometre = 1000 metres"],
                method=["Heron gains %d - 7600 = %d metres each second." % (7600 + diff, diff), "%d km is %d metres." % (gap, gap * 1000),
                        "%d / %d = %d seconds." % (gap * 1000, diff, secs)],
                nudge="Only the difference of the speeds counts.", first="Find how much faster Heron is.", scene="transfer")


TEMPLATES = ((_pad_ratio, _pad_bolts, _pad_percent), (_lift_time, _lift_distance, _lift_units), (_burn_fuel, _burn_time, _burn_ratio),
             (_orbit_period, _orbit_speed, _orbit_average), (_move_mix, _move_burn, _move_catch))


def practice_id(stage, n):
    return "x:%d:%d" % (stage, n)


def sheet(seed_text, stage, n):
    """Sheet number `n` (from 1) of the Practice Pad of `stage` for this seed."""
    r = seed.Rng(seed_text).fork("%d:%d" % (stage, n))
    templates = TEMPLATES[stage]
    spec = templates[(n - 1) % len(templates)](r)
    out = num(practice_id(stage, n), spec["title"], "Practice Pad: a fresh set of numbers.", spec["givens"], spec["ask"], spec["unit"],
              spec["answer"], spec["expr"], spec["page"], spec["method"], spec["nudge"], spec["first"], places=spec["places"],
              reminders=spec.get("reminders", ()), scene=spec["scene"])
    out["stage"], out["number"], out["practice"] = stage, n, True
    return out
