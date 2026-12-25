"""RunState (one run: resources, events, damage, payout, scoring) and the creation of the first live run."""

import copy
import time
import math

import aftermath_runstate as runstate
from aftermath_extrasdata import MARATHON_KNOWLEDGE_CAP
from aftermath_achievements import _note_achievement_progress, _season_run_finished
from aftermath_boss import (
    BOSS_PHASES, BOSS_REUSES_EMERGENCY_ACTIONS, BOSS_SEVERITY_FACTOR, boss_knowledge,
)
from aftermath_bonuses import (
    DEFAULT_LOOK, TIMER_MAX_STEP, adaptive_growth_bonus, category_memory_bonus, category_mitigation_bonus,
    category_skill_bonus, early_warning_mitigation_bonus, entry_aid, founding_owned,
    founding_star_resources, look_for_skill_count, mutual_aid_mitigation_bonus, neighbour_aid_due,
    convoy_arrive, convoy_given, extra_rules, note_marathon,
    record_societal_memory, run_timer_enabled, starting_resilience_bonus, starting_resources_bonus,
)
from aftermath_challenges import _note_challenge_result, _note_gauntlet_result, _record_shared_daily, file_run_ghost
from aftermath_chronicle import _chronicle_payout_notes, chronicle_note
from aftermath_citizens import (
    CITIZENS, GAMBLER_BONUS_PER_UNIT, GAMBLER_LOSS, citizen_bonus, clean_citizens, fates, remember, wage,
)
from aftermath_mutation import MUTATIONS, clean_mutation
from aftermath_custom import clean_tuning, cycled, knowledge_multiplier
from aftermath_districts import (
    DEFAULT_DISTRICT, DISTRICT_HITS, DISTRICT_MITIGATION_PER_UNIT, DISTRICT_ORDER, auto_layout, income_units, placed, resilience_part,
)
from aftermath_gauntlet import GAUNTLETS, GAUNTLET_TREE_OFF, clean_gauntlet_key
from aftermath_mystery import MYSTERY_NODES, mystery_hit, mystery_node_active
from aftermath_monuments import earn_monument
from aftermath_pastruns import _report_hardest_schedule, expected_damage_range
from aftermath_persist import (
    _now, note_curriculum_run, run_log_history, save_highest_awarded_run, save_legacy_event_counts,
    save_legacy_events, save_meta, save_run_history, save_run_log_history, skill_tree_strength, societal_memory,
)
from aftermath_rules import (
    DEFAULT_SCENARIO, EVENT_BASE_DAMAGE, EVENT_LABEL, EVENT_SCHEDULE, FLAWLESS_BONUS_KNOWLEDGE, FOG_SIGHT_SKILLS, GROWTH_COST,
    GROWTH_INCOME_PER_UNIT, MAX_MITIGATION, RESILIENCE_COST, RESILIENCE_MITIGATION_PER_UNIT, SCENARIOS,
    SKILLS, STARTING_RESOURCES, entry_is_flawless, event_severity, flawless_count, severity_label,
)
from aftermath_skillmap import record_skill_progress
from aftermath_variants import (
    BET_RETURN_SHARE, BET_STAKE, CURSE_FLOOD_FACTOR, CURSE_GROWTH_FACTOR, DEFAULT_TWIST, EMERGENCY_ACTIONS,
    INSIGHT_BONUS_KNOWLEDGE, INSURANCE_RECOVER_SHARE, OMENS, TWISTS, bet_limit, clean_curses, clean_twist,
    curse_multiplier, insight_for, insurance_premium, omen_for,
)


class RunState:
    marathon = False  # R4-PA-5: set on a marathon run only

    def __init__(self, run_number=1, extended=False, scenario=DEFAULT_SCENARIO,
                 normalised=False, draw=None, custom_events=None, custom_name=None, challenge=None, gauntlet=None):
        """Reads current skill-tree bonuses at creation time — a new run
        starts a little more capable than the last, per unlocked skills.

        `extended` (E18: optional extended-run mode) picks a per-instance
        `schedule` — the same fixed EVENT_SCHEDULE repeated twice for a
        longer, harder-fought run, or the plain schedule otherwise. Every
        schedule-length-dependent method below reads self.schedule rather
        than the module-level EVENT_SCHEDULE directly, so a normal run's
        behavior (and every test pinned to it) is completely unchanged —
        only a run explicitly started as `extended` ever sees the longer
        list."""
        self.run_number = run_number
        self.extended = extended
        # E17a: which scenario's schedule this run follows (unknown names
        # fall back to the classic mix).
        self.scenario = scenario if isinstance(scenario, str) and scenario in SCENARIOS else DEFAULT_SCENARIO
        self.schedule = self._scenario_schedule()
        # E-13: a player-built schedule replaces the scenario's (never extended).
        self.custom_events = None
        self.custom_name = None
        if custom_events and all(e in EVENT_LABEL for e in custom_events):
            self.custom_events = list(custom_events)
            self.custom_name = custom_name if isinstance(custom_name, str) and custom_name else None
            self.schedule = list(custom_events)
            self.extended = False
        # GE-11: a gauntlet run plays a hand-built schedule with fixed severities. With GAUNTLET_TREE_OFF (Af4) it is built
        # normalised, like a friend's challenge: no tree, no memory, no options, no knowledge, so its par is one proved number.
        self.gauntlet = clean_gauntlet_key(gauntlet)
        if self.gauntlet:
            self.schedule = list(GAUNTLETS[self.gauntlet]["events"])
            self.extended, self.custom_events, self.custom_name = False, None, None
            normalised = normalised or GAUNTLET_TREE_OFF
        # E-4: a challenge run (a friend's run code) ignores the player's own tree: no starting
        # bonuses, no skill or memory mitigation, severity from the code's draw at the
        # un-widened band. `challenge` keeps the code and the sender's result for comparison.
        self.normalised = bool(normalised)
        # GE-7: the curses taken for this run (keys of CURSES, in catalogue order); saved only when there are any.
        self.curses = ()
        self.draw = int(draw) if draw is not None else run_number
        self.challenge = challenge if self.normalised and isinstance(challenge, dict) else None
        self.event_index = 0
        # GE-25: the settlement's look, fixed when the run starts (a friend's challenge run ignores the tree).
        self.look = DEFAULT_LOOK if self.normalised else look_for_skill_count(skill_tree_strength())
        self.resources = (
            STARTING_RESOURCES + starting_resources_bonus(self._unlocked())
            + (0 if self.normalised else founding_star_resources())  # GE-10: the Founding stars' perk
        )
        self.resilience_capacity = starting_resilience_bonus(self._unlocked())
        self.growth_capacity = adaptive_growth_bonus(self._unlocked())
        self.damage_taken = 0.0
        self.event_log = []
        # Z-3d: the resources left after each event so far (one number per event), the live side of the ghost.
        # Saved only when the run can be compared with a ghost; a save from before it has none.
        self.resources_log = []
        # Achievements ("profitable_run") need to compare a run's *final*
        # resources against what it actually started with -- which varies
        # run to run once skill-tree bonuses affect starting resources, so
        # this is captured once here rather than re-deriving it later from
        # STARTING_RESOURCES + starting_resources_bonus() (the latter would
        # silently drift if more skills unlock mid-run... they can't, but
        # capturing it explicitly avoids relying on that being true).
        self.starting_resources = self.resources
        # GE-18: one entry per allocation click this between-event phase, as
        # (kind, units). Not part of get_state(): after a load, or once an
        # event resolves, there is nothing to undo.
        self.allocation_history = []
        # GE-23: the optional run timer. `timed` is None until the run's first action, then True (counted from
        # that action with the timer on) or False (the timer was off, or was switched off, so this run has no time).
        self.timed = None
        self.elapsed = 0.0
        self._timer_last = None
        # E-18: how the most recent event's damage was worked out. In memory
        # only (never saved): after a load there is no breakdown to show.
        self.last_breakdown = None
        # GE-24: the starting twist this run began with (a key of TWISTS). Saved only when it is not "none".
        self.twist = DEFAULT_TWIST
        # GE-6 / GE-12: emergency actions spent this run, the one paid for the next event, and the cover held for it.
        self.emergency_used = []
        self.emergency_armed = None
        self.cover = None  # {"kind": "insurance"|"bet", "paid": int, "limit": float}
        # GE-27: opt-in lucky breaks and dark omens (saved only when on).
        self.omens = False
        # GE-28: opt-in critical insights (saved only when on).
        self.insight = False
        # E-6: opt-in custom rules ({"events", "resources", "damage", "income"}); None is a standard run (saved only when set).
        self.tuning = None
        # GE-19: the Mutation of the Day this run plays under ("" for a normal run), fixed once chosen.
        self.mutation = ""
        # GE-9: the named citizens serving this run and the wages paid for them (saved only when there are any).
        self.citizens = ()
        self.citizen_wages = 0
        # FY-34 / GE-3: opt-in fog of war: events out of sight are hidden until they arrive (saved only when on).
        self.fog = False
        # GE-4: the opt-in Compound Disaster boss (two more events at the end of the schedule; saved only when on).
        self.boss = False
        # GE-8: the opt-in districts mode. `layout` is None in a classic run; in districts mode it is
        # {"res": {district: units}, "grow": {district: units}} and the placed units are all there is (saved only when on).
        self.layout = None
        self.district_cursor = DEFAULT_DISTRICT  # where bought units go; a view choice, never saved
        self._alloc_districts = []  # the district each undoable purchase went to

    @property
    def off_records(self):
        """A boss (GE-4), districts (GE-8), custom-rules (E-6), citizens (GE-9) or mutation (GE-19) run plays by different
        numbers, so it is kept off records, ghosts, codes and the leaderboard."""
        return bool(self.boss or self.layout is not None or self.tuning or self.citizens or self.mutation) or extra_rules(self)

    def _scenario_schedule(self):
        """The scenario's own list of events (twice over for an Extended Run)."""
        base = SCENARIOS[self.scenario]["schedule"]
        return base * 2 if self.extended else base

    # ---- E-6: custom rules -----------------------------------------------------------------------
    def set_tuning(self, value, force=False):
        """Applies (or with None removes) the custom sliders, taking the previous settings back first. Same rules as
        set_omens, and a built schedule or a friend's challenge has none. `force` is for load_state, whose saved
        resources already include the starting-resources change."""
        if self.normalised or self.custom_events or not (force or self.can_change_options()):
            return False
        tuning = clean_tuning(value, len(self._scenario_schedule()))
        had_boss = self.boss
        if had_boss:
            self.set_boss(False, force=True)
        before = self.tuning["resources"] - STARTING_RESOURCES if self.tuning else 0
        after = tuning["resources"] - STARTING_RESOURCES if tuning else 0
        self.tuning = tuning
        schedule = self._scenario_schedule()
        self.schedule = cycled(schedule, tuning["events"]) if tuning else schedule
        if force:
            self.starting_resources += after - before
        else:
            self.resources += after - before
            self.starting_resources = self.resources
        if had_boss:
            self.set_boss(True, force=True)
        return True

    def tuning_multiplier(self):
        """E-6: the difficulty multiplier on knowledge (1.0 for a standard run). Boss phases are not part of it."""
        if not self.tuning:
            return 1.0
        events = self.schedule[:-len(BOSS_PHASES)] if self.boss else self.schedule
        return knowledge_multiplier(events, self.tuning)

    def easier_than_standard(self):
        """E-6: True when the custom rules pay less than standard: such a run earns no playstyle achievement or skill rank."""
        return self.tuning_multiplier() < 1.0

    def can_change_options(self):
        """GE-24: a run's twist (and the other run options) can be chosen only before anything is bought or faced."""
        return self.event_index == 0 and not self.allocation_history and not self.is_complete() and not self.gauntlet

    def set_twist(self, key):
        """GE-24: begins the run with a quirk, taking back the previous one's changes first, so choosing again never
        stacks. Returns False (nothing changed) once the run is under way, and for a friend's challenge run."""
        key = clean_twist(key)
        if not self.can_change_options() or (self.normalised and key != DEFAULT_TWIST):
            return False
        old, new = TWISTS[self.twist], TWISTS[key]
        self.resources += new["resources"] - old["resources"]
        self.resilience_capacity += new["resilience"] - old["resilience"]
        self.growth_capacity += new.get("growth", 0) - old.get("growth", 0)
        self.starting_resources = self.resources
        self.twist = key
        if self.layout is not None:  # GE-8: the starting units follow the twist
            self.layout = auto_layout(self.resilience_capacity, self.growth_capacity)
        return True

    # ---- GE-19: the Mutation of the Day ------------------------------------------------------------
    def set_mutation(self, key):
        """Plays (or with "" stops playing) a daily mutation. Classic mix only, so every row has its event in it."""
        key = clean_mutation(key)
        if self.normalised or not self.can_change_options():
            return False
        if key and (self.scenario != DEFAULT_SCENARIO or self.custom_events):
            key = ""
        self.mutation = key
        return True

    def growth_cost(self):
        return MUTATIONS[self.mutation]["growth_cost"] if self.mutation else GROWTH_COST

    # ---- GE-9: citizens ----------------------------------------------------------------------------
    def set_citizens(self, keys):
        """Takes up to three citizens, paying their wages now and refunding the previous ones first. Same rules as
        set_omens. A citizen who cannot be paid is left out."""
        if not self.can_change_options() or self.normalised:
            return False
        records = runstate.meta.get("citizens", {})
        purse = self.resources + self.citizen_wages
        chosen, paid = [], 0
        for key in clean_citizens(keys):
            if paid + wage(key, records) <= purse:
                chosen.append(key)
                paid += wage(key, records)
        if tuple(chosen) == self.citizens and paid == self.citizen_wages:
            return True
        self.citizens, self.citizen_wages = tuple(chosen), paid
        self.resources = purse - paid
        self.starting_resources = self.resources
        return True

    # ---- GE-8: settlement districts -------------------------------------------------------------
    def set_districts(self, flag):
        """Switches the districts mode on (laying the starting units out in a fixed order) or off. Same rules as set_omens."""
        if self.normalised or self.gauntlet or not self.can_change_options():
            return False
        self.layout = auto_layout(self.resilience_capacity, self.growth_capacity) if flag else None
        self.district_cursor = DEFAULT_DISTRICT
        return True

    def district_pool(self, kind):
        """Units of a kind ('res' or 'grow') owned but not placed (they do nothing until placed)."""
        capacity = self.resilience_capacity if kind == "res" else self.growth_capacity
        return capacity - placed(self.layout, kind)

    def place_unit(self, kind, key):
        """Moves one unplaced unit into a district. Free, and Lift undoes it."""
        if self.layout is None or key not in DISTRICT_ORDER or kind not in ("res", "grow") or self.is_complete():
            return False
        if self.district_pool(kind) < 1:
            return False
        self.layout[kind][key] += 1
        return True

    def lift_unit(self, kind, key):
        """Takes one unit out of a district into the unplaced pool. Free: nothing is lost, it can be placed again."""
        if self.layout is None or key not in DISTRICT_ORDER or kind not in ("res", "grow") or self.is_complete():
            return False
        if self.layout[kind][key] < 1:
            return False
        self.layout[kind][key] -= 1
        return True

    def _trim_layout(self, prefer):
        """After capacity shrank (an undo): drop placed units that no longer exist, from `prefer` first, then the fullest."""
        for kind, capacity in (("res", self.resilience_capacity), ("grow", self.growth_capacity)):
            while placed(self.layout, kind) > capacity:
                key = prefer if self.layout[kind].get(prefer, 0) > 0 else max(DISTRICT_ORDER, key=lambda k: self.layout[kind][k])
                self.layout[kind][key] -= 1

    # ---- GE-6: emergency actions ----------------------------------------------------------------
    def emergency_bonus(self):
        """The extra mitigation the armed emergency action adds to the next event (0 when none is armed)."""
        return EMERGENCY_ACTIONS[self.emergency_armed]["bonus"] if self.emergency_armed in EMERGENCY_ACTIONS else 0.0

    def emergency_status(self, key):
        """(state, why): "ready", "armed", "used", "locked", "short", "capped", "busy" or "closed", and the sentence."""
        action = EMERGENCY_ACTIONS[key]
        if self.is_complete() or self.normalised:
            return "closed", "Emergency actions are not available here."
        if self.boss_phase_at(self.event_index) and not BOSS_REUSES_EMERGENCY_ACTIONS:  # GE-4 / Af3
            return "closed", "Emergency actions are closed for the Compound Disaster."
        if self.emergency_armed == key:
            return "armed", ""
        if key in self.emergency_used:
            return "used", "Already used this run."
        if action["skill"] not in self._unlocked():
            return "locked", f"Unlocked by the {SKILLS[action['skill']]['label']} skill."
        if self.emergency_armed is not None:
            return "busy", "One emergency action per event."
        if self.resources < action["cost"]:
            return "short", f"Needs {action['cost']} resources."
        # FY-34: in fog the coming event is unknown, so "capped" is only said when it would be for every kind of event.
        coming = EVENT_BASE_DAMAGE if self.fogged() else (self.next_event_type(),)
        if min(self.mitigation_for(kind) for kind in coming) >= MAX_MITIGATION - 1e-9:
            return "capped", "Mitigation is already at the cap, so it would add nothing."
        return "ready", ""

    def arm_emergency(self, key):
        """Pays for an emergency action now; it applies to the next event only. Returns True when it was armed."""
        if key not in EMERGENCY_ACTIONS or self.emergency_status(key)[0] != "ready":
            return False
        self.resources -= EMERGENCY_ACTIONS[key]["cost"]
        self.emergency_armed = key
        return True

    def disarm_emergency(self):
        """Cancels the armed action before the event and gives its cost back. Nothing is lost."""
        if self.emergency_armed not in EMERGENCY_ACTIONS or self.is_complete():
            return False
        self.resources += EMERGENCY_ACTIONS[self.emergency_armed]["cost"]
        self.emergency_armed = None
        return True

    # ---- GE-12: insurance and bets ------------------------------------------------------------------
    def cover_quote(self):
        """The prices and limits for the next event, from the preview range the player can see, or None."""
        if self.is_complete() or self.normalised or self.fogged():  # FY-34: the price would give the forecast away
            return None
        low, high = expected_damage_range(self)
        return {"low": low, "high": high, "premium": insurance_premium(low, high), "stake": BET_STAKE, "limit": bet_limit(low, high)}

    def set_cover(self, kind):
        """Buys insurance or places a bet on the next event (one cover at a time). Returns True when it was bought."""
        quote = self.cover_quote()
        if quote is None or self.cover is not None or kind not in ("insurance", "bet"):
            return False
        paid = quote["premium"] if kind == "insurance" else quote["stake"]
        if self.resources < paid:
            return False
        self.resources -= paid
        self.cover = {"kind": kind, "paid": paid, "limit": quote["limit"] if kind == "bet" else 0.0}
        return True

    def clear_cover(self):
        """Cancels the cover before the event: the full price comes back."""
        if self.cover is None or self.is_complete():
            return False
        self.resources += self.cover["paid"]
        self.cover = None
        return True

    def _settle_cover_and_emergency(self, damage):
        """After an event's damage is taken: pays out insurance or a won bet, spends the armed emergency action, and
        returns the extra event_log fields describing them (empty for a plain event)."""
        extras = {}
        if self.cover is not None:
            kind, paid = self.cover["kind"], self.cover["paid"]
            if kind == "insurance":
                back = round(damage * INSURANCE_RECOVER_SHARE, 1)
            else:
                back = round(paid * BET_RETURN_SHARE, 1) if damage <= self.cover["limit"] + 1e-9 else 0
            self.resources += back
            extras["cover"] = {"kind": kind, "paid": paid, "back": back}
            self.cover = None
        if self.emergency_armed in EMERGENCY_ACTIONS:
            extras["emergency"] = self.emergency_armed
            self.emergency_used.append(self.emergency_armed)
            self.emergency_armed = None
        return extras

    # ---- GE-4: the Compound Disaster boss --------------------------------------------------------
    def set_boss(self, flag, force=False):
        """Adds (or removes) the two boss phases at the end of the schedule. Same rules as set_omens, and a built schedule
        has no boss. `force` is for load_state, which rebuilds a saved run that is already under way."""
        if self.normalised or self.custom_events or not (force or self.can_change_options()):
            return False
        flag = bool(flag)
        if flag and not self.boss:
            self.schedule = list(self.schedule) + list(BOSS_PHASES)  # a copy: the scenario's own list is never changed
        elif self.boss and not flag:
            self.schedule = list(self.schedule[:-len(BOSS_PHASES)])
        self.boss = flag
        return True

    def boss_phase_at(self, index):
        """0 for an ordinary event, 1 or 2 for the first or second phase of the boss."""
        start = len(self.schedule) - len(BOSS_PHASES)
        return index - start + 1 if self.boss and index >= start else 0

    # ---- GE-17: mystery nodes (an overlay on the skill tree, kept in meta["mystery"], never in SKILLS) -----------------
    def mystery_active(self, node_id):
        """True when the player owns the node and still owns the skills it needs (a challenge run has neither)."""
        return not self.normalised and mystery_node_active(runstate.meta.get("mystery", ()), runstate.skill_tree.unlocked, node_id)

    def mystery_hits(self, index):
        """The ids of the owned mystery nodes that touch event `index` of this run, in catalogue order."""
        return [node for node in MYSTERY_NODES if self.mystery_active(node) and mystery_hit(node, self.run_number, index)]

    def set_curses(self, keys):
        """GE-7: takes up to three curses for the run (unknown keys are dropped). Same rules as set_omens."""
        if not self.can_change_options() or self.normalised:
            return False
        self.curses = clean_curses(keys)
        return True

    def set_omens(self, flag):
        """GE-27: switches the run's lucky breaks and dark omens on or off. Returns False once the run is under way,
        and for a friend's challenge run (it has the same numbers for everyone)."""
        if not self.can_change_options() or self.normalised:
            return False
        self.omens = bool(flag)
        return True

    def set_fog(self, flag):
        """FY-34: switches the fog of war on or off, under the same rules as set_omens. Insurance and bets are priced
        from the forecast, so switching the fog on gives back any cover already bought."""
        if not self.can_change_options() or self.normalised:
            return False
        self.fog = bool(flag)
        if self.fogged():  # GE-3: cover stays when the skills still show the event it was priced from
            self.clear_cover()
        return True

    def fog_sight(self):
        """GE-3: how many events, counting the one about to hit, a fogged run shows (read from the live tree)."""
        owned = self._unlocked()
        return sum(ahead for skill_id, ahead in FOG_SIGHT_SKILLS.items() if skill_id in owned)

    def fogged(self, index=None):
        """FY-34 / GE-3: True when event `index` (the next one by default) must not be shown: the fog is on, it has not
        arrived and the owned skills do not see that far."""
        index = self.event_index if index is None else index
        return bool(self.fog and not self.normalised and not self.is_complete() and index >= self.event_index + self.fog_sight())

    def fog_hides_later(self):
        """GE-3: True while any event still to come is hidden (for anything that lists or counts them all)."""
        return self.fogged(len(self.schedule) - 1)

    def fog_hint(self):
        """GE-3: what would show more of the schedule, or "" once both sight skills are owned."""
        owned = self._unlocked()
        missing = [
            f"{SKILLS[skill_id]['label']} shows {'the next event' if ahead == 1 else str(ahead) + ' more events'}"
            for skill_id, ahead in FOG_SIGHT_SKILLS.items() if skill_id not in owned
        ]
        if not missing:
            return ""
        return "To see further in fog: " + "; ".join(missing) + "."

    def set_insight(self, flag):
        """GE-28: switches critical insights on or off, under the same rules as set_omens."""
        if not self.can_change_options() or self.normalised:
            return False
        self.insight = bool(flag)
        return True

    def insight_at(self, index):
        """GE-28: True when a flawless defence at event `index` would earn double knowledge (always False when off)."""
        return bool(self.insight and not self.normalised and insight_for(self.run_number, index))

    def insight_count(self):
        """How many of the events faced were a flawless defence at an insight event."""
        return sum(1 for entry in self.event_log if entry.get("insight") is True and entry_is_flawless(entry))

    def omen_at(self, index):
        """GE-27: "lucky", "dark" or None for event `index` of this run (always None with the option off)."""
        if not self.omens or self.normalised:
            return None
        return omen_for(self.run_number, index)

    def severity_modifier(self, index):
        """Everything an option multiplies into an event's severity (1.0 for a plain run)."""
        omen = self.omen_at(index)
        factor = OMENS[omen]["factor"] if omen else 1.0
        if "deluge" in self.curses and self.schedule[index] == "flood":  # GE-7
            factor *= CURSE_FLOOD_FACTOR
        if self.boss_phase_at(index):  # GE-4
            factor *= BOSS_SEVERITY_FACTOR
        if self.tuning:  # E-6
            factor *= self.tuning["damage"] / 100.0
        if self.mutation and self.schedule[index] == MUTATIONS[self.mutation]["event"]:  # GE-19
            factor *= MUTATIONS[self.mutation]["severity"]
        if "lucky_break" in self.mystery_hits(index):  # GE-17: a fixed one event in ten has its damage halved
            factor *= MYSTERY_NODES["lucky_break"]["damage_factor"]
        return factor

    def growth_income_per_unit(self):
        """What one growth unit pays at each event in this run, for sentences."""
        return f"{GROWTH_INCOME_PER_UNIT * self.growth_scale():g}"

    def growth_locked(self):
        """GE-24: Rich Start cannot buy growth this run."""
        return bool(TWISTS[self.twist]["growth_locked"])

    def growth_lost(self):
        return TWISTS[self.twist]["growth_lost"]

    def growth_income(self, event_type=None):
        """The resources growth pays at each event (GE-24: some twists make the first units pay nothing). GE-8: in districts
        mode only placed units pay, and those in a district `event_type` hits pay half."""
        units = self.growth_capacity if self.layout is None else income_units(self.layout, event_type)
        return int(max(0, units - self.growth_lost()) * GROWTH_INCOME_PER_UNIT * self.growth_scale())

    def growth_scale(self):
        """What a growth unit pays compared with the standard: GE-7's Famine curse halves it, E-6 can set it."""
        curse = CURSE_GROWTH_FACTOR if "famine" in self.curses else 1.0
        income = self.tuning["income"] if self.tuning else GROWTH_INCOME_PER_UNIT
        if "gambler" in self.citizens:  # GE-9
            income += GAMBLER_BONUS_PER_UNIT
        return curse * income / GROWTH_INCOME_PER_UNIT

    @property
    def aid_given(self):
        """R-31: resources received from neighbouring towns this run (0 for almost every run). Read from
        the event log, so it survives a save and load with no extra field."""
        return sum(entry_aid(e) for e in self.event_log)

    def _unlocked(self):
        if self.normalised:
            return frozenset()
        owned = runstate.skill_tree.unlocked | founding_owned()
        return owned - {"early_warning"} if "blindfold" in self.curses else owned  # GE-7: the Blindfold curse

    def _memory(self):
        return frozenset() if self.normalised else societal_memory

    def category_bonus(self, event_type):
        return category_mitigation_bonus(event_type, self._unlocked(), self._memory())

    def severity_at(self, index):
        """The severity multiplier for event `index` of this run: the player's own pattern
        (widened by their tree and career), or, in a challenge run, the code's fixed draw at the
        plain band so both players face the same numbers."""
        if self.gauntlet:  # GE-11: written into the table, the same for everyone, never a hash
            return GAUNTLETS[self.gauntlet]["severities"][index] * self.severity_modifier(index)
        if self.normalised:
            return event_severity(self.draw, index, 0, 0)
        return event_severity(self.run_number, index, skill_tree_strength()) * self.severity_modifier(index)

    def is_complete(self):
        return self.event_index >= len(self.schedule)

    def next_event_type(self):
        if self.is_complete():
            return None
        return self.schedule[self.event_index]

    def invest_resilience(self, record=True):
        if self.resources < RESILIENCE_COST:
            return False
        self.resources -= RESILIENCE_COST
        self.resilience_capacity += 1
        if self.layout is not None:
            self.layout["res"][self.district_cursor] += 1  # GE-8: new units go to the selected district
        if record:
            self._record_allocation("resilience", 1)
        _note_achievement_progress(ever_invested_resilience=True)
        if self.mitigation_fraction() >= MAX_MITIGATION:
            _note_achievement_progress(ever_maxed_mitigation=True)
        return True

    def invest_growth(self, record=True):
        if self.growth_locked() or self.resources < self.growth_cost():
            return False
        self.resources -= self.growth_cost()
        self.growth_capacity += 1
        if self.layout is not None:
            self.layout["grow"][self.district_cursor] += 1
        if record:
            self._record_allocation("growth", 1)
        _note_achievement_progress(ever_invested_growth=True)
        return True

    # GE-18: undo of allocation clicks before Resolve.
    def _record_allocation(self, kind, units):
        self._timer_touch()  # GE-23
        self.allocation_history.append((kind, units))
        self._alloc_districts.append(self.district_cursor)  # GE-8

    def _timer_touch(self):
        """GE-23: called at every action. Starts the timer at the run's first action (when the switch is on),
        otherwise adds the time since the last touch, at most TIMER_MAX_STEP seconds at once so a tab left open
        overnight cannot make a run look slow. A timer switched off mid-run ends timing for that run."""
        enabled = run_timer_enabled()
        if self.timed is None:
            self.timed = bool(enabled and not self.normalised)
            self._timer_last = _now() if self.timed else None
            return
        if self.timed and not enabled:
            self.timed = False
            self._timer_last = None
            return
        if self.timed:
            self.tick_timer(_now())

    def tick_timer(self, now):
        if not self.timed or self.is_complete():
            return
        if self._timer_last is not None:
            self.elapsed += min(max(0.0, now - self._timer_last), TIMER_MAX_STEP)
        self._timer_last = now

    def undo_count(self):
        return len(self.allocation_history)

    def undo_last_allocation(self):
        """Gives back the last allocation click's units and resources. Only
        possible before the next Resolve (resolving clears the history)."""
        if not self.allocation_history or self.is_complete():
            return False
        kind, units = self.allocation_history.pop()
        district = self._alloc_districts.pop() if self._alloc_districts else self.district_cursor  # GE-8
        if kind == "resilience":
            self.resilience_capacity -= units
            self.resources += RESILIENCE_COST * units
        elif kind == "preset":  # E-25: one click bought resilience and growth together
            self.resilience_capacity -= units[0]
            self.resources += RESILIENCE_COST * units[0]
            self.growth_capacity -= units[1]
            self.resources += self.growth_cost() * units[1]
        else:
            self.growth_capacity -= units
            self.resources += self.growth_cost() * units
        if self.layout is not None:
            self._trim_layout(district)  # GE-8
        return True

    # E-15: x1 / x5 / Max steps.
    def _raw_mitigation(self):
        return (
            self.resilience_capacity * RESILIENCE_MITIGATION_PER_UNIT
            + early_warning_mitigation_bonus(self._unlocked())
            + mutual_aid_mitigation_bonus(self._unlocked())
        )

    def resilience_units_to_cap(self):
        """How many more resilience units fit before general mitigation
        reaches MAX_MITIGATION (more would be wasted)."""
        if self.layout is not None:  # GE-8: the cap is per district, so it is the selected district's room to its own cap
            return max(0, int(math.ceil(MAX_MITIGATION / DISTRICT_MITIGATION_PER_UNIT - 1e-9)) - self.layout["res"][self.district_cursor])
        gap = MAX_MITIGATION - self._raw_mitigation()
        if gap <= 1e-9:
            return 0
        return int(math.ceil(gap / RESILIENCE_MITIGATION_PER_UNIT - 1e-9))

    def step_units(self, kind, step):
        """Units one click buys at this step size: 1, 5 or "max". x1 keeps
        the original rule (one unit whenever it is affordable); x5 and Max
        stop at the resource limit and, for resilience, at the 85% cap."""
        cost = RESILIENCE_COST if kind == "resilience" else self.growth_cost()
        if kind == "growth" and self.growth_locked():  # GE-24
            return 0
        affordable = int(self.resources // cost)
        if step == 1:
            return 1 if affordable >= 1 else 0
        if kind == "resilience":
            affordable = min(affordable, self.resilience_units_to_cap())
        if step == "max":
            return affordable
        return min(int(step), affordable)

    def invest_steps(self, kind, step):
        """Buys step_units() units as ONE undoable click. Returns the
        number bought (0 when nothing was affordable)."""
        if self.is_complete():
            return 0
        units = self.step_units(kind, step)
        bought = 0
        for _ in range(units):
            ok = self.invest_resilience(record=False) if kind == "resilience" else self.invest_growth(record=False)
            if not ok:
                break
            bought += 1
        if bought:
            self._record_allocation(kind, bought)
        return bought

    def invest_preset(self, resilience, growth):
        """E-25: buys up to `resilience` then `growth` units as ONE undoable click, limited by the
        resources in hand (and, for resilience, by the 85% cap, like x5 and Max). Returns the units
        actually bought as (resilience, growth)."""
        if self.is_complete():
            return 0, 0
        bought_r = bought_g = 0
        for _ in range(min(resilience, self.resilience_units_to_cap())):
            if not self.invest_resilience(record=False):
                break
            bought_r += 1
        for _ in range(growth):
            if not self.invest_growth(record=False):
                break
            bought_g += 1
        if bought_r or bought_g:
            self._record_allocation("preset", (bought_r, bought_g))
        return bought_r, bought_g

    def _resilience_part(self, event_type=None):
        """What the resilience owned gives: 5% a unit in a classic run; in districts mode the average over the districts the
        event hits (all nine when no event is named)."""
        if self.layout is not None:
            return resilience_part(self.layout, event_type)
        return self.resilience_capacity * RESILIENCE_MITIGATION_PER_UNIT

    def mitigation_fraction(self, event_type=None):
        from_resilience = self._resilience_part(event_type)
        return min(
            MAX_MITIGATION,
            from_resilience + early_warning_mitigation_bonus(self._unlocked()) + mutual_aid_mitigation_bonus(self._unlocked()),
        )

    def mitigation_for(self, event_type):
        """Total damage reduction for one event: the general mitigation
        plus any category-specific specialization bonus, still capped at
        MAX_MITIGATION so nothing ever reaches full immunity."""
        return min(MAX_MITIGATION, self.mitigation_fraction(event_type) + self.category_bonus(event_type) + self.emergency_bonus()
                   + citizen_bonus(self.citizens, event_type))  # GE-9

    def damage_breakdown(self, event_type, severity):
        """E-18: base damage, the severity change, each mitigation source (in
        damage points) and the final damage, in the order the rules apply
        them. general = resilience + early warning + mutual aid is capped at
        MAX_MITIGATION, then the category bonus is added and the total capped
        again; `cap_added_back` is whatever those caps gave back."""
        base = EVENT_BASE_DAMAGE[event_type]
        unmitigated = base * severity
        sources = [
            ("Resilience investment", self._resilience_part(event_type)),
            ("Early Warning Systems", early_warning_mitigation_bonus(self._unlocked())),
            ("Mutual Aid Network", mutual_aid_mitigation_bonus(self._unlocked())),
            ("Category skill", category_skill_bonus(event_type, self._unlocked())),
            ("Societal memory", category_memory_bonus(event_type, self._memory())),
            ("Emergency action", self.emergency_bonus()),  # GE-6
            ("Citizens", citizen_bonus(self.citizens, event_type)),  # GE-9
        ]
        general_raw = sources[0][1] + sources[1][1] + sources[2][1]
        general = min(MAX_MITIGATION, general_raw)
        total = min(MAX_MITIGATION, general + sum(amount for _, amount in sources[3:]))
        raw_total = sum(amount for _, amount in sources)
        return {
            "type": event_type,
            "base": base,
            "severity": severity,
            "unmitigated": unmitigated,
            "sources": [
                {"label": label, "fraction": amount, "damage": unmitigated * amount}
                for label, amount in sources
                if amount > 0
            ],
            "cap_added_back": unmitigated * (raw_total - total),
            "mitigation": total,
            "final": unmitigated * (1 - total),
        }

    def resolve_next_event(self):
        """Applies growth income, then resolves the next scheduled event's
        damage (reduced by resilience mitigation). No-op once the run is
        complete."""
        if self.is_complete():
            return False

        self._timer_touch()  # GE-23
        hits = self.mystery_hits(self.event_index)  # GE-17
        event_type = self.schedule[self.event_index]
        income = self.growth_income(event_type)  # GE-24: a twist can make the first units pay nothing; GE-8: hit districts pay half
        self.resources += income * 2 if "windfall" in hits else income
        aid = neighbour_aid_due(self)  # R-31: planned, shown beforehand, a fixed function of the run number
        convoy = convoy_arrive(self)  # R4-PA-1
        self.resources += aid + convoy

        severity = self.severity_at(self.event_index)
        damage = EVENT_BASE_DAMAGE[event_type] * severity * (1 - self.mitigation_for(event_type))
        self.last_breakdown = self.damage_breakdown(event_type, severity)  # E-18
        self.resources = max(0.0, self.resources - damage)
        self.damage_taken += damage
        extras = self._settle_cover_and_emergency(damage)  # GE-6 / GE-12
        phase = self.boss_phase_at(self.event_index)
        if phase:
            extras["boss"] = phase  # GE-4: the saved log says which entries were the boss
        omen = self.omen_at(self.event_index)  # GE-27
        insight = self.insight_at(self.event_index)  # GE-28
        self.event_log.append({
            "type": event_type, "damage": damage, "severity": severity,
            **({"aid": aid} if aid else {}), **({"convoy": convoy} if convoy else {}), **({"omen": omen} if omen else {}), **({"mystery": hits} if hits else {}),
            **({"hit": list(DISTRICT_HITS[event_type])} if self.layout is not None else {}), **extras,
        })
        if self.tuning and self.tuning["damage"] < 100:
            self.event_log[-1]["scale"] = self.tuning["damage"] / 100.0  # E-6: flawless is judged against the scaled base
        fate = fates(self.citizens, self.event_log[-1], self.event_index) if self.citizens else {}  # GE-9
        if fate:
            self.event_log[-1]["citizens"] = fate
            if fate.get("gambler") == "lost":
                self.resources = max(0.0, self.resources - GAMBLER_LOSS)
        if insight and entry_is_flawless(self.event_log[-1]):
            self.event_log[-1]["insight"] = True  # GE-28: only a flawless defence at an insight event earns the double
        self.event_index += 1
        self.resources_log.append(self.resources)  # Z-3d
        self.allocation_history = []  # GE-18: nothing to undo after Resolve
        self._alloc_districts = []
        easier = self.easier_than_standard()  # E-6
        if entry_is_flawless(self.event_log[-1]) and not easier:
            _note_achievement_progress(ever_flawless_defense=True)  # GE-15

        _note_achievement_progress(ever_faced_event=True)
        if severity_label(severity) == "severe" and self.resources > 0 and not easier:
            _note_achievement_progress(ever_survived_severe_event=True)

        if self.is_complete() and self.gauntlet:
            _note_gauntlet_result(self)  # GE-11: a gauntlet earns nothing for the tree; it ticks the gauntlet list
        elif self.is_complete() and self.normalised:
            _note_challenge_result(self)  # E-4: a friend's challenge earns nothing for the tree
            _record_shared_daily(self)  # Z-5c: Today's run on today's seed counts once in the shared daily record
        elif self.is_complete() and self.marathon:
            note_marathon(self)  # R4-PA-5
        elif self.is_complete():
            if self.run_number > runstate.highest_awarded_run:
                runstate.skill_tree.add_knowledge(self.knowledge_points_earned())
                runstate.skill_tree.save()
                multiplier = self.tuning_multiplier()  # E-6: history compares runs on the Classic scale
                comparable = self.run_score() * multiplier if self.tuning else self.run_score()
                runstate.run_history.append(comparable)
                save_run_history(runstate.run_history)
                runstate.memory_just_formed = record_societal_memory(self.event_log, self.run_score())  # E29
                runstate.curriculum_just_completed = None if self.custom_events or self.tuning else note_curriculum_run(self)  # E19
                runstate.legacy_events.update(entry["type"] for entry in self.event_log)
                save_legacy_events(runstate.legacy_events)
                # E4: build out the legacy system beyond its original
                # single-flavor-text-line shape -- a per-event-type
                # *count* of how many times this settlement has weathered
                # each kind of event, alongside the pre-existing
                # ever-weathered set above (which legacy_message() still
                # uses unchanged).
                for entry in self.event_log:
                    runstate.legacy_event_counts[entry["type"]] = runstate.legacy_event_counts.get(entry["type"], 0) + 1
                save_legacy_event_counts(runstate.legacy_event_counts)
                # E7: persist this run's full event-by-event breakdown
                # (not just its final score, which run_history already
                # tracks) so players can review a specific past run later.
                run_log_history.append(
                    {
                        "run_number": self.run_number,
                        "score": self.run_score(),
                        "resilience_capacity": self.resilience_capacity,
                        "growth_capacity": self.growth_capacity,
                        "damage_taken": self.damage_taken,
                        "knowledge_earned": self.knowledge_points_earned(),
                        # E-1: the skill-tree strength this run was played at
                        # (older logs lack it and are left out of the band stat).
                        "skill_strength": skill_tree_strength(),
                        "skills": sorted(s for s in self._unlocked() if s in SKILLS),  # which runs used a skill
                        "date": time.strftime("%Y-%m-%d", time.localtime(_now())),
                        "event_log": copy.deepcopy(self.event_log),
                        # E-13: runs on a player-built schedule are tagged (older logs lack the field).
                        **({"custom_schedule": self.custom_name or "Unnamed"} if self.custom_events else {}),
                        # R-31: a run that received neighbour aid is tagged and kept off every comparison.
                        **({"neighbour_aid": self.aid_given} if self.aid_given else {}),
                        **({"convoy": convoy_given(self)} if convoy_given(self) else {}),
                        # GE-25: the settlement's look this run, only written when it is not the default.
                        **({"look": self.look} if self.look != DEFAULT_LOOK else {}),
                        # GE-24 / GE-27: the options this run was played with, only when they were on.
                        **({"twist": self.twist} if self.twist != DEFAULT_TWIST else {}),
                        **({"omens": True} if self.omens else {}),
                        **({"insight": True} if self.insight else {}),
                        **({"citizens": list(self.citizens)} if self.citizens else {}),  # GE-9
                        **({"mutation": self.mutation} if self.mutation else {}),  # GE-19
                        **({"fog": True} if self.fog else {}),  # FY-34
                        **({"curses": list(self.curses)} if self.curses else {}),
                        **({"boss": True} if self.boss else {}),
                        **({"districts": True} if self.layout is not None else {}),
                        # E-6: a custom-rules run keeps its settings and its score on the Classic scale.
                        **({"tuning": dict(self.tuning), "comparable": comparable} if self.tuning else {}),
                        # GE-23: the run's time, only when the timer was on for the whole run. Never affects a score.
                        **({"seconds": int(self.elapsed)} if self.timed and self.elapsed >= 1 else {}),
                    }
                )
                save_run_log_history(run_log_history)
                runstate.highest_awarded_run = self.run_number
                save_highest_awarded_run(runstate.highest_awarded_run)
                if self.citizens and not easier:  # GE-9: their fates carry into later runs
                    records, veterans = remember(runstate.meta.get("citizens", {}), self.event_log, self.citizens)
                    runstate.meta["citizens"] = records
                    save_meta()
                    for key in veterans:
                        person = CITIZENS[key]
                        chronicle_note(
                            "citizen", f"{person['name']} became a veteran {person['role'].lower()} and now asks no wage.",
                            after=self.run_number,
                        )
                file_run_ghost(self)  # Z-3d
                _chronicle_payout_notes(self)  # E-7: a memory that formed and a lesson that was finished
                earn_monument(self)  # GE-30: a top-three score leaves a monument
                if not easier:
                    record_skill_progress(self)  # E-11: proven use of the skills owned, once per paid-out run
                _season_run_finished(self.resources)
                if not self.custom_events and not self.off_records:  # E-13 / GE-4 / GE-8 / E-6: a changed run never competes on the board
                    _report_hardest_schedule(self)  # E23

                # Playstyle achievements -- only recorded the first time a
                # given run_number genuinely completes (same guard as the
                # knowledge/history/legacy payout above), so reloading a
                # stale pre-completion save and re-resolving it can't
                # re-trigger these either.
                if easier:  # E-6: an easier-than-standard run earns no achievement from its numbers
                    return True
                if self.resources > self.starting_resources + self.citizen_wages:  # GE-9: wages do not lower the bar
                    _note_achievement_progress(ever_profitable_run=True)
                if self.growth_capacity >= 3 and self.growth_capacity > self.resilience_capacity:
                    _note_achievement_progress(ever_growth_heavy_run=True)
                if self.resilience_capacity >= 3 and self.resilience_capacity > self.growth_capacity:
                    _note_achievement_progress(ever_resilience_heavy_run=True)
                if self.growth_capacity >= 2 and self.growth_capacity == self.resilience_capacity:
                    _note_achievement_progress(ever_balanced_run=True)
                # E15: a narrow deep-investment run (5+ in one track, none
                # in the other) and a broad run (3+ in both) are both
                # rewarded; a third achievement needs both.
                if max(self.growth_capacity, self.resilience_capacity) >= 5 and min(
                    self.growth_capacity, self.resilience_capacity
                ) == 0:
                    _note_achievement_progress(ever_deep_specialist_run=True)
                if self.growth_capacity >= 3 and self.resilience_capacity >= 3:
                    _note_achievement_progress(ever_broad_generalist_run=True)

        return True

    def run_score(self):
        """How well the settlement weathered the run — just the resources
        it has left. Reflects both good mitigation (less damage) and good
        growth (more income to absorb it)."""
        return self.resources

    def knowledge_points_earned(self):
        """Currency for the skill tree. Floored at 1 — per the hope angle,
        even a rough run always contributes some permanent capability,
        never zero. GE-15: each Flawless Defense adds a bonus point."""
        return self.knowledge_breakdown()["total"]

    def knowledge_breakdown(self):
        """E-23: where the run's knowledge points come from."""
        raw = round(self.run_score() / 20)
        base = max(1, raw)
        factor = self.custom_knowledge_factor()
        if factor < 1.0:
            base = max(1, round(base * factor))
        multiplier_rules = self.tuning_multiplier()  # E-6
        if self.tuning:
            base = max(1, round(max(0, raw) * multiplier_rules))
        flawless = flawless_count(self.event_log)
        insights = self.insight_count()  # GE-28
        _faced, boss_held, boss_bonus = boss_knowledge(self.event_log)  # GE-4
        bonus = flawless * FLAWLESS_BONUS_KNOWLEDGE + insights * INSIGHT_BONUS_KNOWLEDGE + boss_bonus
        flawless_bonus = bonus - insights * INSIGHT_BONUS_KNOWLEDGE - boss_bonus
        if multiplier_rules < 1.0:  # E-6: easier rules scale the flawless points too (a soft damage scale makes them easy)
            scaled = round(flawless_bonus * multiplier_rules)
            bonus, flawless_bonus = bonus - flawless_bonus + scaled, scaled
        before_curses = base + bonus
        multiplier = curse_multiplier(self.curses)  # GE-7: never below 1, so a curse can only add
        total = max(before_curses, int(before_curses * multiplier + 0.5))
        return {
            "curse_multiplier": multiplier,
            "curse_bonus": total - before_curses,
            "insights": insights,
            "resources": self.run_score(),
            "raw": raw,
            "base": base,
            "floor_applied": raw < 1,
            "flawless": flawless,
            "flawless_bonus": flawless_bonus,
            "rules_multiplier": multiplier_rules,
            "boss_bonus": boss_bonus,
            "boss_held": boss_held,
            "insight_bonus": insights * INSIGHT_BONUS_KNOWLEDGE,
            "total": min(total, MARATHON_KNOWLEDGE_CAP) if self.marathon else total,
            "schedule_factor": factor,
        }

    def custom_knowledge_factor(self):
        """E-13: a hand-built schedule earns knowledge in proportion to how much damage it throws
        compared with the Classic mix (at most the full amount), so a short, gentle schedule
        cannot be farmed for knowledge. Every built-in scenario and the extended run are
        untouched (factor 1.0)."""
        if not self.custom_events:
            return 1.0
        total = sum(EVENT_BASE_DAMAGE[e] for e in self.custom_events)
        reference = sum(EVENT_BASE_DAMAGE[e] for e in EVENT_SCHEDULE)
        return min(1.0, total / reference)


runstate.run = RunState()
