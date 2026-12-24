"""GE-4: the Compound Disaster boss, as fixed numbers and pure helpers (no state, no browser calls).

An optional last event for a run (chosen in Run options before the first event): a Storm followed straight away by an
Infrastructure Failure, two phases of one disaster, each 1.25x as severe as the same event would be. Nothing about it is
luck: the severity of each phase comes from the same fixed run-number pattern as every other event, the hint says what
it needs, and facing it always pays knowledge (holding both phases pays more). It never takes anything away."""

from aftermath_rules import EVENT_LABEL, HELD_PREVENTED_FRACTION, RESILIENCE_MITIGATION_PER_UNIT, RESILIENCE_COST, entry_mitigation

BOSS_NAME = "Compound Disaster"
BOSS_PHASES = ("storm", "infrastructure_failure")
BOSS_SEVERITY_FACTOR = 1.25  # each phase's severity is this much higher than the same event's would be
BOSS_FACED_KNOWLEDGE = 4  # knowledge for facing both phases (so a bad boss run still adds to the tree)
BOSS_HELD_KNOWLEDGE = 4  # extra for holding both phases: each prevented at least HELD_PREVENTED_FRACTION of its damage
# Af3 (owner question, recommended answer applied): the boss reuses the existing emergency actions, one armed before each
# phase like any other event. Set False and the two boss phases close the emergency actions instead (nothing else changes).
BOSS_REUSES_EMERGENCY_ACTIONS = True


def boss_phase_of(entry):
    """1 or 2 for an event_log entry that was a boss phase, else 0 (older logs and saves have no `boss` key)."""
    value = entry.get("boss") if isinstance(entry, dict) else None
    return value if value in (1, 2) and not isinstance(value, bool) else 0


def boss_held(event_log):
    """True when the log holds both phases and each prevented at least half of the damage it would have done."""
    phases = {boss_phase_of(e): e for e in event_log if boss_phase_of(e)}
    if set(phases) != {1, 2}:
        return False
    return all((entry_mitigation(e) or 0.0) + 1e-9 >= HELD_PREVENTED_FRACTION for e in phases.values())


def boss_knowledge(event_log):
    """(faced, held, bonus): the knowledge the boss adds to a finished run (0 when it was not faced to the end)."""
    faced = {boss_phase_of(e) for e in event_log} >= {1, 2}
    if not faced:
        return False, False, 0
    held = boss_held(event_log)
    return True, held, BOSS_FACED_KNOWLEDGE + (BOSS_HELD_KNOWLEDGE if held else 0)


def boss_phase_text(phase):
    """'Compound Disaster, phase 1 of 2: Storm'."""
    return f"{BOSS_NAME}, phase {phase} of 2: {EVENT_LABEL[BOSS_PHASES[phase - 1]]}"


def boss_intro_text():
    return (
        f"{BOSS_NAME}: after the last event, a {EVENT_LABEL[BOSS_PHASES[0]]} and then an {EVENT_LABEL[BOSS_PHASES[1]]}, "
        f"each {BOSS_SEVERITY_FACTOR:g}× as severe. Facing both pays +{BOSS_FACED_KNOWLEDGE} knowledge; holding both "
        f"(each prevents at least half of its damage) pays +{BOSS_FACED_KNOWLEDGE + BOSS_HELD_KNOWLEDGE}. "
        "This run is kept off records, ghosts and run codes."
    )


def _needs(run, event_type):
    """(mitigation now, resilience units still needed to hold the phase) for one boss phase."""
    have = min(1.0, run.mitigation_fraction() + run.category_bonus(event_type))
    gap = max(0.0, HELD_PREVENTED_FRACTION - have)
    units = int(-(-round(gap / RESILIENCE_MITIGATION_PER_UNIT, 9) // 1))
    return have, units


def boss_hint(run):
    """The one line that says what the boss needs, right now. '' when the run has no boss."""
    if not getattr(run, "boss", False):
        return ""
    if run.is_complete():
        faced, held, bonus = boss_knowledge(run.event_log)
        if not faced:
            return ""
        return f"{BOSS_NAME} faced: " + ("both phases held" if held else "not both phases held") + f", +{bonus} knowledge."
    if run.fog_hides_later():  # FY-34: the hint names both phases' needs
        return f"{BOSS_NAME} comes last. The fog hides what it needs until it arrives."
    start = len(run.schedule) - len(BOSS_PHASES)
    if run.event_index < start:
        steps = f"{start - run.event_index} event{'s' if start - run.event_index != 1 else ''} before it"
        have1, need1 = _needs(run, BOSS_PHASES[0])
        have2, need2 = _needs(run, BOSS_PHASES[1])
        return (
            f"{BOSS_NAME} comes last ({steps}). To hold a phase you need 50% mitigation against it: you have {have1 * 100:.0f}% "
            f"against the storm and {have2 * 100:.0f}% against the infrastructure failure"
            + (f" (about {max(need1, need2)} more resilience unit{'s' if max(need1, need2) != 1 else ''}, {max(need1, need2) * RESILIENCE_COST} resources)" if max(need1, need2) else " (enough already)")
            + ". " + ("Emergency actions can be armed before each phase." if BOSS_REUSES_EMERGENCY_ACTIONS else "Emergency actions are closed for the boss.")
        )
    phase = run.event_index - start + 1
    have, need = _needs(run, BOSS_PHASES[phase - 1])
    return (
        f"{boss_phase_text(phase)}. You have {have * 100:.0f}% mitigation against it; holding it needs 50%"
        + (f" (about {need} more resilience unit{'s' if need != 1 else ''})." if need else " (you are there).")
        + (" Arm one emergency action now if you have one." if BOSS_REUSES_EMERGENCY_ACTIONS and phase == 2 else "")
    )
