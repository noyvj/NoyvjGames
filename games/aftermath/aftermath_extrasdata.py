"""R4-PA: fixed tables and pure helpers for the "More to do" extras (goals, keepsakes, night view, convoys, clinic,
marathon). No browser calls and no state, so it can sit early in the module list."""

# R4-PA-6: three resilience goals, always shown, finishable in any order. A branch's level is one for each skill owned
# in it plus the use ranks (E-11) those skills have earned. Reaching level 5 unlocks a picture-only touch in the Night
# After view; nothing about the numbers changes.
GOAL_LEVEL = 5
GOAL_BRANCHES = {
    "weather": {"label": "Weather", "skills": ("early_warning", "climate_hardening"), "reward": "Aurora sky"},
    "community": {"label": "Community", "skills": ("community_reserves", "mutual_aid_network", "civic_preparedness"),
                  "reward": "Lantern parade"},
    "building": {"label": "Building", "skills": ("reinforced_infrastructure", "adaptive_growth"),
                 "reward": "Glass greenhouse"},
}


def goal_rows(unlocked, rank_of, names):
    """One row per branch: level, whether the goal is met, and the next thing that would raise the level."""
    rows = []
    for key, branch in GOAL_BRANCHES.items():
        owned = [s for s in branch["skills"] if s in unlocked]
        level = len(owned) + sum(rank_of(s) for s in owned)
        missing = [s for s in branch["skills"] if s not in unlocked]
        if level >= GOAL_LEVEL:
            step = "Done. " + branch["reward"] + " shows in the Night After view."
        elif missing:
            step = f"Next: unlock {names[missing[0]]}."
        else:
            step = "Next: use these skills in runs to raise their ranks."
        rows.append({
            "id": key, "label": branch["label"], "level": min(level, GOAL_LEVEL), "of": GOAL_LEVEL,
            "done": level >= GOAL_LEVEL, "reward": branch["reward"], "next": step,
        })
    return rows
