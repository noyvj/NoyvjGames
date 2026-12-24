"""One day, lived. `simulate` takes a character's state, the composed day and the bonuses in force, and returns what changed. No randomness, no clock."""

import curve
import schedule
from blocks import BLOCKS, KIND_PLEASANT, PRODUCTIVE

NEED_HOURS = 7.5
DEBT_CAP = 16.0
ROUGH = 25
STAR_BARS = {"easy": (48, 60), "normal": (56, 68), "hard": (64, 76)}


def clamp(value, low, high):
    return max(low, min(high, value))


def new_body(chronotype="neither", wake=None):
    wake = curve.WAKE_BY_CHRONOTYPE[chronotype] if wake is None else wake
    return {"day": 0, "energy": 70, "mood": 60, "focus": 50, "rhythm": 40, "debt": 0.0,
            "shift": curve.signed_gap(wake, curve.REFERENCE_WAKE), "recent": [], "streak": 0, "best_streak": 0, "scrolls": 0}


def phase_hours(body):
    return body["shift"] / 60.0


def ceiling(body, bonus=None):
    return int(clamp(100 - 3 * body["debt"] + (bonus or {}).get("ceiling", 0), 40, 100))


def in_window(start, length, window, phase):
    if window is None:
        return False
    low, high = window
    middle = ((start + length / 2.0) / 60.0 - phase) % 24
    return low <= middle <= high if low <= high else middle >= low or middle <= high


def block_fit(block, body):
    """0-100: how well the hour suits the block. Sleep and naps like the low hours, everything else the high ones."""
    kind, start, length = block["kind"], block["start"], block["length"]
    level = curve.average(start, length, phase_hours(body), body["rhythm"])
    if kind == "sleep":
        level = 100 - level
    elif kind == "nap":
        level = 85 if in_window(start, length, BLOCKS["nap"]["best"], phase_hours(body)) else 45
    if in_window(start, length, BLOCKS[kind]["best"], phase_hours(body)):
        level += 8
    return int(round(clamp(level, 0, 100)))


def anchors(day):
    """(wake, sleep start, first meal) for the Rhythm comparison; None where the day has none."""
    plan = [[b["kind"], b["start"], b["length"]] for b in day]
    sleep = schedule.main_sleep(plan)
    wake = curve.wrap(sleep[1] + sleep[2]) if sleep else None
    meals = [b["start"] for b in day if b["kind"] == "meal"]
    base = wake if wake is not None else 0
    first = min(meals, key=lambda m: curve.wrap(m - base)) if meals else None
    return [wake, sleep[1] if sleep else None, first]


def rhythm_score(today, recent):
    """How close today's wake, sleep and first meal were to the last five days. A first day scores a neutral 60."""
    if today[0] is None:
        return 20
    if not recent:
        return 60
    gaps = []
    for k in range(3):
        usual = curve.mean_time([r[k] for r in recent if r[k] is not None])
        if usual is None:
            continue
        gaps.append(curve.gap(today[k], usual) if today[k] is not None else 120)
    if not gaps:
        return 60
    return int(clamp(round(100 - (sum(gaps) / len(gaps)) * 0.6), 0, 100))


def stars_for(score, level):
    two, three = STAR_BARS.get(level, STAR_BARS["normal"])
    return 3 if score >= three else 2 if score >= two else 1


def simulate(body, day, bonus=None, level="normal", nudge=None):
    """(new body, report). `bonus` holds numbers from upgrades, habits, likes and the workplace; `nudge` is the effect of an event choice."""
    bonus = bonus or {}
    nudge = nudge or {}
    likes = bonus.get("likes", ())
    dislikes = bonus.get("dislikes", ())
    rough = body["energy"] < ROUGH or body["mood"] < ROUGH

    sleep_min = sum(b["length"] for b in day if b["kind"] == "sleep")
    nap_min = sum(b["length"] for b in day if b["kind"] == "nap")
    hours_slept = sleep_min / 60.0 + nap_min / 60.0 * 0.8
    top = ceiling(body, bonus)
    restore = 0.0
    fits, weighted, weight = [], 0.0, 0.0
    spend = gain_mood = output = goodwill = 0.0
    focus_fits = []
    work_hours = 0.0
    power_nap = False
    for block in day:
        kind, hours = block["kind"], block["length"] / 60.0
        info = BLOCKS[kind]
        fit = block_fit(block, body)
        fits.append((fit, kind, block["start"]))
        factor = 0.4 + fit / 100.0
        if kind == "sleep":
            restore += min(hours, 10) * 8 * (0.7 + 0.5 * fit / 100.0) * (1 + bonus.get("sleep", 0))
        elif kind == "nap":
            restore += hours * 10 * (1 + bonus.get("nap", 0))
            if block["length"] <= 30 and fit >= 80:
                power_nap = True
        mood_rate = info["mood"] + bonus.get("mood_" + kind, 0)
        if kind in likes:
            mood_rate = mood_rate * 1.5 if mood_rate > 0 else mood_rate * 0.5
        elif kind in dislikes:
            mood_rate = mood_rate * 0.5 if mood_rate > 0 else mood_rate - 1
        energy_rate = info["energy"] + bonus.get("energy_" + kind, 0)
        spend += energy_rate * hours
        gain_mood += clamp(mood_rate * hours, -20, 16) * (factor if mood_rate > 0 else 1.0)
        if info["output"]:
            rate = info["output"] * (1 + bonus.get("output", 0) if kind in ("work", "deep", "meeting") else 1)
            earned_hours = hours
            if kind in ("work", "deep", "meeting"):
                earned_hours = max(0.0, min(hours, 9 - work_hours)) + 0.4 * max(0.0, hours - max(0.0, 9 - work_hours))
                work_hours += hours
            output += rate * earned_hours * factor
        goodwill += info["goodwill"] * hours * factor
        if info["focus"]:
            focus_fits.append((fit, hours))
        if kind in PRODUCTIVE or kind in KIND_PLEASANT or kind == "exercise":
            weighted += fit * hours
            weight += hours

    morning = clamp(0.3 * body["energy"] + restore + 12, 5, top)
    energy = int(round(clamp(morning + spend + (6 if power_nap else 0) + nudge.get("energy", 0), 5, top)))

    pleasant = any(b["kind"] in KIND_PLEASANT for b in day)
    mood = 0.6 * body["mood"] + 20 + 0.45 * gain_mood + bonus.get("mood_day", 0) + nudge.get("mood", 0)
    if work_hours > 9:
        mood -= (work_hours - 9) * 4
    if not pleasant:
        mood -= 6
    mood = int(round(clamp(mood, 5, 100)))

    debt = body["debt"] + max(0.0, NEED_HOURS - hours_slept)
    if hours_slept >= NEED_HOURS:
        debt -= 0.5 + (hours_slept - NEED_HOURS)
    debt = round(clamp(debt, 0.0, DEBT_CAP), 2)

    if focus_fits:
        total = sum(h for _f, h in focus_fits)
        focus = sum(f * h for f, h in focus_fits) / total
    else:
        focus = curve.average(curve.wrap(curve.REFERENCE_WAKE + body["shift"] + 120), 120, phase_hours(body), body["rhythm"])
    focus = int(round(clamp(focus * (0.6 + morning / 220.0) + nudge.get("focus", 0), 0, 100)))

    today = anchors(day)
    score = rhythm_score(today, body["recent"])
    rhythm = int(round(body["rhythm"] * 0.55 + score * 0.45))
    recent = (body["recent"] + [today])[-5:]
    shift = curve.entrain(body["shift"], [r[0] for r in recent if r[0] is not None], bonus.get("entrain", curve.STEP_LIMIT))

    multiplier = curve.multiplier(rhythm)
    output = (output * multiplier) * (0.5 if rough else 1.0) * (1 + bonus.get("pay", 0))
    output = max(0, int(round(output + nudge.get("output", 0))))
    if mood >= 70:
        goodwill += 2
    goodwill = max(0, int(round(goodwill + nudge.get("goodwill", 0))))

    fit_day = weighted / weight if weight else 30.0
    day_score = int(round(0.4 * fit_day + 0.3 * rhythm + 0.15 * energy + 0.15 * mood))
    stars = stars_for(day_score, level)
    streak = body["streak"] + 1 if rhythm >= 70 else 0
    scrolls = body["scrolls"] + 1 if any(b["kind"] == "scroll" for b in day) else 0

    after = {"day": body["day"] + 1, "energy": energy, "mood": mood, "focus": focus, "rhythm": rhythm, "debt": debt, "shift": shift,
             "recent": recent, "streak": streak, "best_streak": max(body["best_streak"], streak), "scrolls": scrolls}
    plain = [[b["kind"], b["start"], b["length"]] for b in day]
    report = {"day": after["day"], "stars": stars, "score": day_score, "output": output, "goodwill": goodwill, "rough": rough,
              "energy": energy - body["energy"], "mood": mood - body["mood"], "rhythm": rhythm - body["rhythm"],
              "sleep": int(sleep_min + nap_min), "multiplier": multiplier, "power_nap": power_nap,
              "full_ring": schedule.covered(plain) >= curve.DAY, "slept": any(b["kind"] == "sleep" for b in day),
              "shift": shift - body["shift"]}
    useful = [f for f in fits if f[1] not in ("commute", "scroll", "rest")]
    if useful:
        best = max(useful)
        worst = min(useful)
        report["best"] = [best[1], best[2], best[0]]
        report["worst"] = [worst[1], worst[2], worst[0]]
    wake = today[0]
    report["wake"] = wake
    return after, report
