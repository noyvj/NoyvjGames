"""Rival ranches (GF-4) and their one-liners (GF-26). Opt-in: nothing is shown until the box in the Modes panel is ticked.

Big Ag Barry and Organic Olive are not stored ghosts: each is a small fixed strategy played on a fresh FarmState for as
many rounds as your farm has played, under the same ranch rules and season swing, with no daily perk. Nothing is random,
so the same round always meets the same rivals. The third rival, the community median, comes from saved farms and is
filled in by community-rival.js (the page fetches it; Python only leaves a place for it).
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import html

from js import document

import herd_runstate as runstate
from herd_model import FarmState, rule
from herd_ladder import ladder_eligible

RIVAL_MAX_ROUNDS = 200  # rivals stop playing here; a longer farm is compared with their round 200
RIVAL_JUDGE_ROUND = 10  # a win is written down from this round on
BARRY_PAYBACK_ROUNDS = 12  # Barry buys a cow when this many rounds of its income would pay for it
BARRY_RESERVE = 40.0  # and keeps this much in the bank
OLIVE_HERD = 4  # Olive keeps this many cows and never buys a lever

RIVALS = (
    {"id": "barry", "name": "Big Ag Barry", "style": "buys every cow that pays for itself and never buys a lever"},
    {"id": "olive", "name": "Organic Olive", "style": f"keeps {OLIVE_HERD} cows, buys no levers and lets the money sit"},
)
RIVAL_IDS = tuple(r["id"] for r in RIVALS)
RIVAL_NAMES = {r["id"]: r["name"] for r in RIVALS}

RIVAL_LINES = {
    "barry": {
        "ahead": ["Fine, you out-earned me. I still have more cows.", "Clean and rich? Who taught you that?", "I will just buy another barn. Probably."],
        "behind": ["More cows, more money. Simple!", "Levers? I have never met one.", "Look at this herd. Do not look at the haze."],
        "split": ["You have one number on me. I have the other.", "Close race. Buy more cows, that is my advice.", "I see you being careful over there."],
    },
    "olive": {
        "ahead": ["Lovely work. A big farm that breathes easier than my little one.", "You grew and stayed clean. I take notes.", "My four cows are impressed."],
        "behind": ["Small and steady suits me.", "No rush. The air over here is fine.", "I did not buy a thing and the bank is still happy."],
        "split": ["You have the money or the air. Can you have both?", "Halfway there. The levers are worth a look.", "Nice farm. Watch the haze."],
    },
}

_cache = {}


def _barry_turn(farm):
    while True:
        payback = farm.grow_herd_cost() / (BARRY_PAYBACK_ROUNDS * 5.0 * max(0.05, 1 - farm.pressure_fraction()))
        if payback > 1 or farm.funds - farm.grow_herd_cost() < BARRY_RESERVE or not farm.grow_herd():
            return


def _olive_turn(farm):
    while farm.herd_size < OLIVE_HERD and farm.grow_herd():
        pass


_TURNS = {"barry": _barry_turn, "olive": _olive_turn}


def simulate(rival_id, rounds, variation=False):
    """The rival's farm after `rounds` advanced rounds: {"funds", "methane", "herd"}. Deterministic and cached."""
    rounds = max(0, min(RIVAL_MAX_ROUNDS, int(rounds)))
    key = (rival_id, rounds, bool(variation), tuple(sorted(runstate.ranch_rules.items())))
    if key not in _cache:
        boon, runstate.daily_boon = runstate.daily_boon, None  # rivals take no daily perk
        try:
            farm = FarmState()
            farm.variation_enabled = bool(variation)
            for _ in range(rounds):
                _TURNS[rival_id](farm)
                farm.advance_round()
        finally:
            runstate.daily_boon = boon
        if len(_cache) > 64:
            _cache.clear()
        _cache[key] = {"funds": farm.funds, "methane": farm.methane, "herd": farm.herd_size}
    return dict(_cache[key])


def band(funds, methane, rival):
    """'ahead' (more funds AND less methane), 'behind' (neither) or 'split'."""
    richer = funds > rival["funds"]
    cleaner = methane < rival["methane"]
    return "ahead" if richer and cleaner else ("behind" if not richer and not cleaner else "split")


def standing_words(funds, methane, rival):
    money = "more funds" if funds > rival["funds"] else ("less funds" if funds < rival["funds"] else "same funds")
    air = "less methane" if methane < rival["methane"] else ("more methane" if methane > rival["methane"] else "same methane")
    mark = "\u2713 " if band(funds, methane, rival) == "ahead" else ""
    return f"{mark}{money}, {air}"


def standings():
    """[(rival spec, rival numbers)] at your round, or [] when rivals are off (or in the sandbox)."""
    farm = runstate.farm
    if not farm.rivals_enabled or runstate.sandbox_active:
        return []
    return [(spec, simulate(spec["id"], farm.round_number - 1, farm.variation_enabled)) for spec in RIVALS]


def update_rival_wins():
    """Writes down any rival you now lead on both counts, from round RIVAL_JUDGE_ROUND. Returns the new names."""
    farm = runstate.farm
    if farm.round_number < RIVAL_JUDGE_ROUND or not farm.rivals_enabled or not ladder_eligible():
        return []
    new = []
    for spec, rival in standings():
        if spec["id"] not in runstate.rivals_beaten and band(farm.funds, farm.methane, rival) == "ahead":
            runstate.rivals_beaten.append(spec["id"])
            new.append(spec["name"])
    return new


def clean_beaten(raw):
    if not isinstance(raw, list):
        return []
    return [rival_id for rival_id in RIVAL_IDS if rival_id in raw]


def rival_quip():
    """GF-26: one line from one rival (they take turns) about where you stand, or '' before the first round is played."""
    farm = runstate.farm
    rows = standings()
    if not rows or farm.round_number <= 1:
        return ""
    spec, rival = rows[farm.round_number % len(rows)]
    lines = RIVAL_LINES[spec["id"]][band(farm.funds, farm.methane, rival)]
    return f"{spec['name']}: {lines[(farm.round_number // len(rows)) % len(lines)]}"


def rivals_box_html():
    """The opt-in box inside the Modes panel."""
    checked = " checked" if runstate.farm.rivals_enabled else ""
    beaten = ", ".join(RIVAL_NAMES[i] for i in runstate.rivals_beaten) or "none yet"
    parts = [
        '<p class="meter-label">Rival ranches (optional)</p>',
        f'<label class="settings-checkbox-label"><input type="checkbox" data-act="toggle:rivals"{checked}> Show rival ranches beside your farm</label>',
    ]
    if runstate.farm.rivals_enabled:
        notes = "".join(f"<li><strong>{html.escape(r['name'])}</strong> {html.escape(r['style'])}.</li>" for r in RIVALS)
        parts.append(f'<ul class="modes-list">{notes}</ul>')
        parts.append(
            f'<p class="comparison-message">Lead a rival on funds AND methane from round {RIVAL_JUDGE_ROUND} on to beat them. Beaten so far: {html.escape(beaten)}.</p>'
        )
    return "".join(parts)


def rival_table_html():
    farm = runstate.farm
    rows = [f'<tr><th scope="row">You</th><td>{farm.funds:.0f}</td><td>{farm.methane:.0f}</td><td></td></tr>']
    for spec, rival in standings():
        rows.append(
            f'<tr><th scope="row">{html.escape(spec["name"])}</th><td>{rival["funds"]:.0f}</td><td>{rival["methane"]:.0f}</td>'
            f'<td>{html.escape(standing_words(farm.funds, farm.methane, rival))}</td></tr>'
        )
    return (
        f'<table class="rival-table" data-round="{farm.round_number}" data-start="{rule("starting_funds"):.0f}" data-funds="{farm.funds:.2f}" data-methane="{farm.methane:.2f}">'
        f'<caption>Rival ranches at round {farm.round_number}</caption>'
        '<thead><tr><th scope="col">Farm</th><th scope="col">Funds</th><th scope="col">Methane</th><th scope="col">You have</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def render_rivals():
    """The opt-in box and the live strip under the advisor. Runs from render_modes()."""
    document.getElementById("rivals-box").innerHTML = rivals_box_html()
    strip = document.getElementById("rival-strip")
    shown = bool(standings())
    strip.hidden = not shown
    quip = rival_quip()
    bubble = f'<p id="rival-bubble" class="advisor-bubble">{html.escape(quip)}</p>' if quip else ""
    strip.innerHTML = rival_table_html() + bubble if shown else ""
