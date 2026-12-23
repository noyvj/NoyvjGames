"""Between-round events: research-grant notes (GG-16; crisis events join them in GG-4). Opt-in, off by default, chosen
before round 1, and every roll is a fixed function of the round (nothing is luck)."""

import zlib

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_model import region, region_b, region_c, region_d
from thaw_rules import CRITICAL_ACCELERATION_FACTOR, GRANT_CHANCE, GRANT_FIRST_ROUND, GRANT_GAMBLE, GRANT_SAFE
from thaw_sciencelog import _log_action

_REGIONS = {"A": region, "B": region_b, "C": region_c}
_notes = []  # sentences for the screen-reader announcement after the next Advance Round


def event_roll(salt, round_number):
    """A fixed roll in [0, 1) for one (salt, round) pair: the same run always rolls the same way, and the
    schedule can be worked out in advance. Like cascade_roll, never a random number."""
    return (zlib.crc32(f"{salt}:{int(round_number)}".encode()) % 1000) / 1000.0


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


def export_events_state(state):
    g = runstate.grants
    if g["on"]:
        state["grants"] = dict(g)


def import_events_state(data, problems):
    grants = _clean_grants(data.get("grants"))
    runstate.grants = grants or new_grants()
    if "grants" in data and grants is None:
        problems.append("research grants")
    del _notes[:]
