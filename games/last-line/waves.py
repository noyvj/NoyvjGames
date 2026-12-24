"""Last Line -- what a wave contains. Endless waves are a pure function of (seed, wave); campaign waves are authored in levels.json.

A wave is {"groups": [{"kind", "count", "gap", "delay"}], "hp": percent, "bonus": gold}. Every gate takes its share of each group."""

import seed as noyvj_seed

from content import ENEMIES, WAVES

THEMES = ("mixed", "rush", "swarm", "brute")
FAVOURED = {"rush": "hare", "swarm": "moth", "brute": "boar"}
START_GOLD = WAVES["start"]["gold"]
START_LIVES = WAVES["start"]["lives"]


def endless_hp(wave):
    """Health grows with a gentle curve, so towers must keep improving."""
    over = max(0, wave - 1)
    return 100 + WAVES["hp"]["per_wave"] * over + over * over * WAVES["hp"]["square_tenths"] // 10


def wave_bonus(wave):
    return WAVES["bonus"]["base"] + WAVES["bonus"]["per_wave"] * min(wave, WAVES["bonus"]["cap_wave"])


def endless_wave(seed_text, wave):
    """The kinds unlocked by this wave, in a seeded order, one of them favoured from wave four on."""
    rng = noyvj_seed.Rng("%s/wave/%d" % (seed_text, wave))
    rows = {r["kind"]: r for r in WAVES["kinds"] if wave >= r["first_wave"] and r["kind"] in ENEMIES}
    theme = THEMES[rng.below(len(THEMES))] if wave >= 4 else "mixed"
    favoured = FAVOURED.get(theme) if FAVOURED.get(theme) in rows else None
    groups = []
    delay = 0
    for kind in rng.shuffled(list(rows)):
        row = rows[kind]
        count = row["count"] + (wave - row["first_wave"]) * row["per_wave_halves"] // 2
        if favoured:
            count = count * 3 // 2 if kind == favoured else count * 2 // 3
        count = max(1, min(WAVES["max_per_kind"], count))
        groups.append({"kind": kind, "count": count, "gap": row["gap"], "delay": delay})
        delay += 15 + count * row["gap"] // 2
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
