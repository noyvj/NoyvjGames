"""Last Line -- what a wave contains. Endless waves are a pure function of (seed, wave); campaign waves are authored in levels.json.

A wave is {"groups": [{"kind", "count", "gap", "delay"}], "hp": percent, "bonus": gold}. Every gate takes its share of each group."""

import seed as noyvj_seed

from content import ENEMIES

FIRST_WAVE = {"beetle": 1, "hare": 3, "moth": 4, "boar": 6}
MAX_PER_KIND = 40
THEMES = ("mixed", "rush", "swarm", "brute")
START_GOLD = 150
START_LIVES = 20


def endless_hp(wave):
    """Health grows with a gentle curve, so towers must keep improving."""
    over = max(0, wave - 1)
    return 100 + 9 * over + over * over * 7 // 10


def wave_bonus(wave):
    return 24 + 3 * min(wave, 30)


def _counts(wave):
    return {
        "beetle": 4 + wave,
        "hare": 2 + (wave - 3),
        "moth": 5 + (wave - 4),
        "boar": 1 + (wave - 6) // 2,
    }


def endless_wave(seed_text, wave):
    rng = noyvj_seed.Rng("%s/wave/%d" % (seed_text, wave))
    kinds = [k for k, first in FIRST_WAVE.items() if k in ENEMIES and wave >= first]
    theme = THEMES[rng.below(len(THEMES))] if wave >= 4 else "mixed"
    favoured = {"rush": "hare", "swarm": "moth", "brute": "boar"}.get(theme)
    counts = _counts(wave)
    groups = []
    delay = 0
    for kind in rng.shuffled(kinds):
        count = counts[kind]
        if favoured and kind != favoured:
            count = count * 2 // 3
        elif favoured:
            count = count * 3 // 2
        count = max(1, min(MAX_PER_KIND, count))
        gap = {"beetle": 8, "hare": 7, "moth": 3, "boar": 18}[kind]
        groups.append({"kind": kind, "count": count, "gap": gap, "delay": delay})
        delay += 15 + count * gap // 2
    return {"groups": groups, "hp": endless_hp(wave), "bonus": wave_bonus(wave)}


def spawns(wave_spec, gates):
    """The spawn list the simulator takes: (tick, enemy id, gate), in time order."""
    out = []
    for g, group in enumerate(wave_spec["groups"]):
        for k in range(group["count"]):
            out.append((group["delay"] + k * group["gap"], group["kind"], (g + k) % gates, g, k))
    out.sort(key=lambda s: (s[0], s[3], s[4]))
    return [s[:3] for s in out]


def contents(wave_spec):
    """[(enemy id, how many)] in the order they arrive, each kind once."""
    total, order = {}, []
    for group in wave_spec["groups"]:
        if group["kind"] not in total:
            order.append(group["kind"])
        total[group["kind"]] = total.get(group["kind"], 0) + group["count"]
    return [(k, total[k]) for k in order]
