"""Memory Archivist -- the three goals always on screen, picked from the achievements. Any order, never a deadline."""

import achievements

MILESTONES = ("first_memory", "ten_restored", "twenty_restored", "all_forty")
BANK_GOALS = ("kitchen_done", "corridors_done", "garden_done", "night_done", "last_winter")
CARE_GOALS = ("clean_run", "no_hints", "deep_clean", "quiet_listener", "whole_story")


def next_goals(fact_values, count=3):
    rows = {a["id"]: a for a in achievements.view(fact_values)}
    picked = []
    for group in (BANK_GOALS, MILESTONES, CARE_GOALS):
        open_ones = [i for i in group if not rows[i]["earned"]]
        if open_ones:
            picked.append(open_ones[0])
    for i in BANK_GOALS + CARE_GOALS + MILESTONES:
        if len(picked) >= count:
            break
        if not rows[i]["earned"] and i not in picked:
            picked.append(i)
    return [rows[i] for i in picked[:count]]
