"""The body clock: a made-up alertness curve for play. Pure functions, no state. It is a game curve, not science.

Hours are 0-24. `phase` is how far (in hours) the curve is shifted: 0 means the neutral chronotype, +2 an owl-ish clock. `amp` comes
from the Rhythm meter: a steady routine makes the peaks taller, a jumbled one flattens them and adds a little wobble.
"""

import math

DAY = 1440
REFERENCE_WAKE = 450                      # 07:30, the wake time of a clock with no shift
WAKE_BY_CHRONOTYPE = {"lark": 390, "neither": 450, "owl": 570}
CHRONOTYPE_LABELS = {"lark": "Early bird", "neither": "In between", "owl": "Night owl"}
STEP_LIMIT = 30                           # most minutes the clock drifts toward a new routine in one day


def wrap(minutes):
    return int(minutes) % DAY


def gap(a, b):
    """Shortest distance in minutes between two times of day."""
    d = abs(wrap(a) - wrap(b))
    return min(d, DAY - d)


def signed_gap(a, b):
    """a minus b, in -720..719."""
    return (int(a) - int(b) + 720) % DAY - 720


def mean_time(times):
    """The circular mean of some times of day (minutes), or None for an empty list."""
    if not times:
        return None
    x = sum(math.cos(2 * math.pi * t / DAY) for t in times)
    y = sum(math.sin(2 * math.pi * t / DAY) for t in times)
    if abs(x) < 1e-9 and abs(y) < 1e-9:
        return wrap(times[-1])
    return wrap(round(math.atan2(y, x) / (2 * math.pi) * DAY))


def _bump(t, centre, width):
    d = min(abs(t - centre), 24 - abs(t - centre))
    return math.exp(-(d * d) / (2 * width * width))


def amplitude(rhythm):
    return 0.7 + max(0, min(100, rhythm)) * 0.004


def multiplier(rhythm):
    """Bonus on what a day earns: x1.0 up to Rhythm 50, rising to x1.5 at 100."""
    return round(1.0 + max(0, min(100, rhythm) - 50) / 100.0, 2)


def alertness(hour, phase=0.0, rhythm=50):
    """0-100 for one moment of the day."""
    t = (hour - phase) % 24
    shape = 32 * math.cos(2 * math.pi * (t - 15) / 24) + 12 * _bump(t, 10.5, 2.0) - 16 * _bump(t, 14, 1.1)
    wobble = 5 * max(0, 50 - rhythm) / 50.0 * math.sin(t * 2.6)
    return max(0.0, min(100.0, 50 + amplitude(rhythm) * shape + wobble))


def average(start, length, phase=0.0, rhythm=50):
    """Mean alertness over a stretch of minutes (which may run past midnight)."""
    steps = max(1, length // 15)
    return sum(alertness(wrap(start + 15 * i + 7) / 60.0, phase, rhythm) for i in range(steps)) / steps


def phase_target(wake_times):
    """Minutes of shift the clock is heading for, from recent wake times."""
    mean = mean_time(wake_times)
    return 0 if mean is None else signed_gap(mean, REFERENCE_WAKE)


def entrain(shift, wake_times, step=STEP_LIMIT):
    """One day of drift: at most `step` minutes toward the recent routine."""
    if not wake_times:
        return shift
    delta = signed_gap(phase_target(wake_times), shift)
    delta = max(-step, min(step, delta))
    return signed_gap(shift + delta, 0)
