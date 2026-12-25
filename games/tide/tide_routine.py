"""R4-PI-27: the tide routine, the same three-step harbour round each season. It counts, and it never expires or nags."""

from tide_keep import button, c_int, field, hget, hset, keep_add, keep_ids, note, section

ROUTINE = (
    ("Read the tide gauge", lambda s: f"Sea level {s.sea_level:.0f}. {s.tide_text()}"),
    ("Walk the seawall", lambda s: f"{s.current_tier()['name']}: {s.rows_dry_count()} rows dry behind it."),
    ("Log the water", lambda s: f"Acidity {s.acidity:.1f}, fishing yield {s.fish_yield_multiplier() * 100:.0f}%. Written in the book."),
)
field("routine_season", 0, c_int(0, 10**6))
field("routine_step", 0, c_int(0, len(ROUTINE)))
field("routine_rounds", 0, c_int(0, 10**6))
field("routine_streak", 0, c_int(0, 10**6))
field("routine_last", 0, c_int(0, 10**6))  # season of the last finished round


def routine_step(state):
    return hget(state, "routine_step") if hget(state, "routine_season") == state.season else 0


def do_step(state, index):
    """Steps go in order. Finishing the third counts a round; consecutive seasons make a streak."""
    step = routine_step(state)
    if index != step or step >= len(ROUTINE):
        return False
    hset(state, "routine_season", state.season)
    hset(state, "routine_step", step + 1)
    if step + 1 == len(ROUTINE):
        streak = hget(state, "routine_streak") + 1 if hget(state, "routine_last") == state.season - 1 else 1
        hset(state, "routine_streak", streak)
        hset(state, "routine_last", state.season)
        hset(state, "routine_rounds", hget(state, "routine_rounds") + 1)
        for mark in (1, 5, 10, 25):
            if hget(state, "routine_rounds") >= mark:
                keep_add("rounds", str(mark))
    return True


def routine_body(state):
    step = routine_step(state)
    lines = []
    for i, (label, report) in enumerate(ROUTINE):
        if i < step:
            lines.append(note(f"\u2713 {i + 1}. {label}: {report(state)}"))
        else:
            lines.append(f'<div class="hb-row">{button("routine", "step", f"{i + 1}. {label}", arg=i, off=i != step)}</div>')
    done = note("This season's round is done. See you next season.") if step == len(ROUTINE) else ""
    marks = ", ".join(sorted(keep_ids("rounds"), key=int))
    return ("".join(lines) + done + note(f"Rounds walked this run: {hget(state, 'routine_rounds')}. Seasons in a row: {hget(state, 'routine_streak')}.")
            + note(f"Round milestones reached: {marks or 'none yet'} (1, 5, 10, 25)."))


def routine_act(state, name, arg):
    if arg.isdigit() and do_step(state, int(arg)):
        label, report = ROUTINE[int(arg)]
        return report(state)
    return "That step is not next."


section("routine", "life", "Tide routine", "The same three steps each season, if you like a calm round. It is never required.", routine_body, routine_act)
