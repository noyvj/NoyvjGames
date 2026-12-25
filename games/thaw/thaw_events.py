"""Between-round events: research-grant notes (GG-16) and crisis events with a countdown (GG-4). Both are opt-in, off by
default, chosen before round 1, and every roll is a fixed function of the round (nothing is luck)."""

import zlib

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_model import deg, region, region_b, region_c, region_d
from thaw_rules import (
    CRISIS_CHANCE, CRISIS_FIRST_ROUND, CRISIS_KINDS, CRISIS_MAX_ACTIVE, CRISIS_NEED, CRITICAL_ACCELERATION_FACTOR,
    GRANT_CHANCE, GRANT_FIRST_ROUND, GRANT_GAMBLE, GRANT_SAFE,
)
from thaw_sciencelog import _log_action

_REGIONS = {"A": region, "B": region_b, "C": region_c}
_notes = []  # sentences for the screen-reader announcement after the next Advance Round


def event_roll(salt, round_number):
    """A fixed roll in [0, 1) for one (salt, round) pair: the same run always rolls the same way, and the
    schedule can be worked out in advance. Like cascade_roll, never a random number."""
    return (zlib.crc32(f"{salt}:{int(round_number)}".encode()) % 1000) / 1000.0


def add_note(text):
    """Queues one sentence for the screen-reader announcement after the next Advance Round."""
    _notes.append(text)


def take_announcements():
    text = " ".join(_notes)
    del _notes[:]
    return text


def _can_toggle():
    return not runstate.run_over and all(r.round_number == 1 for r in (region, region_b, region_c, region_d))


def _units(r):
    return r.capacity["preserve"] + r.capacity["monitor"]


# ===========================================================================
# GG-16: research-grant notes. With grants on, a note now and then offers a choice: take GRANT_SAFE funds now, or
# GRANT_GAMBLE funds that pay only if no managed region is critical after the next round. Notes arrive on a fixed
# schedule (a roll of the round number), the odds are shown with the offer from the regions' own projections, the
# safe pick is always there and a note can simply be passed. Funds go to Region A.
# ===========================================================================
def new_grants(on=False):
    return {"on": bool(on), "offer": None, "gamble": None, "safe": 0, "won": 0, "lost": 0}


def can_toggle_grants():
    return _can_toggle()


def set_grants(on):
    if not _can_toggle():
        return False
    runstate.grants = new_grants(on)
    return True


def projected_to_tip():
    """The managed regions whose next round is projected to be critical, from their live numbers."""
    return [
        label for label, r in _REGIONS.items()
        if r.projected_next_acceleration() >= CRITICAL_ACCELERATION_FACTOR
    ]


def gamble_odds_text():
    tips = projected_to_tip()
    if not tips:
        return "Odds right now: it pays out, because no region is projected to go critical next round."
    return (
        f"Odds right now: it would not pay out, because Region {', '.join(tips)} is projected to go critical next "
        "round. Protecting it first changes that."
    ) if len(tips) == 1 else (
        f"Odds right now: it would not pay out, because Regions {', '.join(tips)} are projected to go critical next "
        "round. Protecting them first changes that."
    )


def grant_note_due(round_number):
    """True when the schedule puts a note in this round (no note while one is open or a gamble is waiting)."""
    g = runstate.grants
    return (
        g["on"] and not runstate.run_over and round_number >= GRANT_FIRST_ROUND
        and g["offer"] is None and g["gamble"] is None and event_roll("grant", round_number) < GRANT_CHANCE
    )


def take_grant(choice):
    """'safe' (funds now), 'gamble' (decide next round) or 'pass' (decline). Returns True when it took."""
    g = runstate.grants
    if g["offer"] is None or choice not in ("safe", "gamble", "pass"):
        return False
    g["offer"] = None
    if choice == "safe":
        region.funds += GRANT_SAFE
        g["safe"] += 1
        _log_action("A", f"a research grant of {GRANT_SAFE:.0f} funds was taken.")
    elif choice == "gamble":
        g["gamble"] = region.round_number
        _log_action("A", f"a research grant gamble of {GRANT_GAMBLE:.0f} funds was accepted.")
    return True


def resolve_grants():
    """Called once per Advance Round after every region has advanced: settles a waiting gamble, then lets the
    schedule put out the next note."""
    g = runstate.grants
    if not g["on"]:
        return
    if g["gamble"] is not None:
        tipped = [label for label, r in _REGIONS.items() if r.is_critical()]
        g["gamble"] = None
        if tipped:
            g["lost"] += 1
            text = f"the grant gamble did not pay: Region {', '.join(tipped)} went critical. The safe grant is still offered next time."
        else:
            g["won"] += 1
            region.funds += GRANT_GAMBLE
            text = f"the grant gamble paid out: {GRANT_GAMBLE:.0f} funds, because no region went critical."
        _log_action("A", text)
        _notes.append(text[0].upper() + text[1:])
    if grant_note_due(region.round_number):
        g["offer"] = region.round_number
        _notes.append("A research grant note arrived at the station desk.")


def grants_desk_html():
    g = runstate.grants
    if not g["on"]:
        return ""
    if g["offer"] is not None:
        return (
            '<div class="desk-card"><p class="meter-label">Research grant note</p>'
            f'<p class="comparison-message">A funder offers a choice. Take {GRANT_SAFE:.0f} funds now, or gamble for '
            f'{GRANT_GAMBLE:.0f} funds that pay only if no region is critical after next round.</p>'
            f'<p class="comparison-message">{_escape(gamble_odds_text())}</p>'
            '<div class="policy-stance-buttons">'
            f'<button type="button" id="desk-grant-safe" class="secondary" data-action="grant:safe">Take {GRANT_SAFE:.0f} funds now</button>'
            f'<button type="button" id="desk-grant-gamble" class="secondary" data-action="grant:gamble">Gamble for {GRANT_GAMBLE:.0f}</button>'
            '<button type="button" id="desk-grant-pass" class="secondary" data-action="grant:pass">No thanks</button>'
            '</div></div>'
        )
    if g["gamble"] is not None:
        return (
            '<div class="desk-card"><p class="meter-label">Grant gamble waiting</p>'
            f'<p class="comparison-message">{GRANT_GAMBLE:.0f} funds pay out after the next round if no region is '
            f'critical then. {_escape(gamble_odds_text())}</p></div>'
        )
    return ""


def grants_setup_text():
    g = runstate.grants
    if not g["on"]:
        return (
            f"Off. Switch it on before round 1 to get a research-grant note now and then: take {GRANT_SAFE:.0f} funds, "
            f"or gamble for {GRANT_GAMBLE:.0f} that pay only if no region is critical next round. The odds are shown, "
            "notes come on a fixed schedule and you can always pass. It makes the run unranked."
        )
    return (
        f"On. Notes arrive on a fixed schedule (about one round in {round(1 / GRANT_CHANCE)}, from round "
        f"{GRANT_FIRST_ROUND}). Taken safe: {g['safe']}. Gambles won: {g['won']}, missed: {g['lost']}."
    )


# ===========================================================================
# GG-4: crisis events (wildfire, sinkhole road, heatwave, funding slump). With crises on, the schedule can put a
# warning on one managed region with a countdown of two or three rounds. Investing CRISIS_NEED more Preservation or
# Monitoring unit(s) in that region before the countdown ends defuses it; if not, a small setback lands: a heat bump
# (also added to the no-action line, like a cascade) or a repair bill (never below zero funds).
# ===========================================================================
def new_crises(on=False):
    return {"on": bool(on), "active": [], "defused": 0, "landed": 0}


def can_toggle_crises():
    return _can_toggle()


def set_crises(on):
    if not _can_toggle():
        return False
    runstate.crises = new_crises(on)
    return True


def _kind(key):
    for entry in CRISIS_KINDS:
        if entry[0] == key:
            return entry
    return None


def crisis_text(entry):
    """One warning line, e.g. 'Wildfire in Region B in 2 rounds: add 1 Preservation or Monitoring unit there to defuse it.'"""
    _key, label, effect, amount, _blurb = _kind(entry["kind"])
    when = "at the next Advance Round" if entry["left"] <= 1 else f"in {entry['left']} rounds"
    cost = f"+{amount:g} warming" if effect == "bump" else f"a {amount:.0f}-fund repair bill"
    return f"{label} in Region {entry['region']} {when} ({cost})."


def crisis_defused_now(entry):
    return _units(_REGIONS[entry["region"]]) - entry["base"] >= entry["need"]


def maybe_start_crisis(round_number):
    """Puts out a warning when the schedule says so (never two on one region, at most CRISIS_MAX_ACTIVE at once)."""
    c = runstate.crises
    if not c["on"] or runstate.run_over or round_number < CRISIS_FIRST_ROUND or len(c["active"]) >= CRISIS_MAX_ACTIVE:
        return None
    if event_roll("crisis", round_number) >= CRISIS_CHANCE:
        return None
    label = "ABC"[int(event_roll("crisis-region", round_number) * 3)]
    if any(a["region"] == label for a in c["active"]):
        return None
    key = CRISIS_KINDS[int(event_roll("crisis-kind", round_number) * len(CRISIS_KINDS))][0]
    entry = {
        "kind": key, "region": label, "left": 2 + (1 if event_roll("crisis-fuse", round_number) >= 0.5 else 0),
        "base": _units(_REGIONS[label]), "need": CRISIS_NEED,
    }
    c["active"].append(entry)
    text = crisis_text(entry)
    _log_action(label, f"crisis warning: {text} Defuse it with Preservation or Monitoring.")
    _notes.append(f"Crisis warning. {text}")
    return entry


def _land(entry):
    r = _REGIONS[entry["region"]]
    _key, label, effect, amount, _blurb = _kind(entry["kind"])
    if effect == "bump":
        for target in ((r, region_d) if entry["region"] == "A" else (r,)):  # D mirrors A's no-action line
            target.temperature += amount
            target.counterfactual_temperature += amount
            if target.temperature_history:
                target.temperature_history[-1] += amount
        what = f"added {deg(amount)} of warming"
    else:
        loss = min(r.funds, amount)
        r.funds -= loss
        what = f"cost {loss:.0f} funds"
    _log_action(entry["region"], f"crisis: the {label.lower()} landed and {what}.")
    _notes.append(f"The {label.lower()} in Region {entry['region']} landed and {what}.")


def resolve_crises():
    """Called once per Advance Round after the regions have advanced, then rolls the next warning."""
    c = runstate.crises
    if not c["on"]:
        return
    for entry in list(c["active"]):
        label = _kind(entry["kind"])[1]
        if crisis_defused_now(entry):
            c["active"].remove(entry)
            c["defused"] += 1
            _log_action(entry["region"], f"crisis defused: the {label.lower()} warning was cleared with protection.")
            _notes.append(f"The {label.lower()} in Region {entry['region']} was defused.")
            continue
        entry["left"] -= 1
        if entry["left"] <= 0:
            c["active"].remove(entry)
            c["landed"] += 1
            _land(entry)
    maybe_start_crisis(region.round_number)


def crises_desk_html():
    c = runstate.crises
    if not c["on"] or not c["active"]:
        return ""
    items = []
    for entry in c["active"]:
        line = _escape(crisis_text(entry))
        if crisis_defused_now(entry):
            line += " Defused: it clears at the next Advance Round."
        else:
            line += _escape(f" Add {entry['need']} Preservation or Monitoring unit there to defuse it.")
        items.append(f"<li>{line}</li>")
    return (
        '<div class="desk-card desk-crisis"><p class="meter-label">Crisis warnings</p>'
        f'<ul class="setup-list">{"".join(items)}</ul></div>'
    )


def crises_setup_text():
    c = runstate.crises
    if not c["on"]:
        return (
            "Off. Switch it on before round 1 to get crisis warnings (wildfire, sinkhole road, heatwave, funding slump) "
            "on a fixed schedule, each with a 2-3 round countdown. Add Preservation or Monitoring to the region in time "
            "and it is defused; otherwise a small setback lands. It makes the run unranked."
        )
    return f"On. Warnings come on a fixed schedule from round {CRISIS_FIRST_ROUND}. Defused: {c['defused']}. Landed: {c['landed']}."


# ===========================================================================
# Save: both blocks are written only while their mode is on, and every field is checked on load.
# ===========================================================================
def _int(value, low, high):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _clean_grants(raw):
    if not isinstance(raw, dict) or raw.get("on") is not True:
        return None
    for key in ("offer", "gamble"):
        if raw.get(key) is not None and not _int(raw.get(key), 1, 1000000):
            return None
    for key in ("safe", "won", "lost"):
        if not _int(raw.get(key, 0), 0, 1000000):
            return None
    return {
        "on": True, "offer": raw.get("offer"), "gamble": raw.get("gamble"),
        "safe": raw.get("safe", 0), "won": raw.get("won", 0), "lost": raw.get("lost", 0),
    }


def _clean_crises(raw):
    if not isinstance(raw, dict) or raw.get("on") is not True or not isinstance(raw.get("active", []), list):
        return None
    if not _int(raw.get("defused", 0), 0, 1000000) or not _int(raw.get("landed", 0), 0, 1000000):
        return None
    active = []
    for entry in raw.get("active", []):
        if not (
            isinstance(entry, dict) and _kind(entry.get("kind")) is not None and isinstance(entry.get("region"), str) and entry["region"] in _REGIONS
            and _int(entry.get("left"), 1, 3) and _int(entry.get("base"), 0, 10000000) and _int(entry.get("need"), 1, 5)
        ):
            return None
        active.append({k: entry[k] for k in ("kind", "region", "left", "base", "need")})
    if len(active) > CRISIS_MAX_ACTIVE:
        return None
    return {"on": True, "active": active, "defused": raw.get("defused", 0), "landed": raw.get("landed", 0)}


def export_events_state(state):
    g = runstate.grants
    if g["on"]:
        state["grants"] = dict(g)
    c = runstate.crises
    if c["on"]:
        state["crises"] = {**c, "active": [dict(a) for a in c["active"]]}


def import_events_state(data, problems):
    grants = _clean_grants(data.get("grants"))
    runstate.grants = grants or new_grants()
    if "grants" in data and grants is None:
        problems.append("research grants")
    crises = _clean_crises(data.get("crises"))
    runstate.crises = crises or new_crises()
    if "crises" in data and crises is None:
        problems.append("crisis events")
    del _notes[:]
