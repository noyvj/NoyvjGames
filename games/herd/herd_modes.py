"""The page side of the optional modes: daily perk (GF-30), certification crate (GF-27), challenge ladder (GF-11),
commodity ticker (GF-7), disasters (GF-8) and the snapshot line (F-5). Each box is built here as plain text and
buttons into an empty container in index.html (#modes-panel); the buttons carry data-act and one click listener on the
panel does the rest (herd_handlers_modes). Part of the split of the old single-file game.py: see "File map" in
games/herd/CLAUDE.md.
"""

import datetime
import html

from js import document

import herd_runstate as runstate
import herd_modifiers as mods
from herd_achievements import _display_milestone_toast
from herd_crate import COSMETIC_ORDER, CRATE_PRIZES, crate_offer, crate_ready, shelf_summary
from herd_ladder import CHALLENGES, MEDALS, MEDAL_GLYPHS, challenge_status, ladder_counts, ladder_eligible, update_medals
from herd_snapshot import challenge_line
from herd_rivals import render_rivals, update_rival_wins
from herd_mix import segment_rows
from herd_rules import WELFARE_MAX
from herd_paddocks import (
    MAP_COLS, MAP_ROWS, PLOT_KINDS, PLOT_ORDER, cleaned_sheds, housed_units, kind_at, linked_paddocks, map_income_bonus,
    map_methane_cut,
)


def _button(act, text, pressed=None, disabled=False, title=""):
    extra = "" if pressed is None else f' aria-pressed="{"true" if pressed else "false"}"'
    extra += " disabled" if disabled else ""
    extra += f' title="{html.escape(title, quote=True)}"' if title else ""
    return f'<button type="button" class="secondary" data-act="{act}"{extra}>{html.escape(text)}</button>'


def _checkbox(act, text, checked):
    return (
        f'<label class="settings-checkbox-label"><input type="checkbox" data-act="{act}"'
        f'{" checked" if checked else ""}> {html.escape(text)}</label>'
    )


def _boon_text(boon_id):
    boon = mods.DAILY_BOONS[boon_id]
    return f"{boon['label']}: {boon['text']}"


def daily_html():
    day = mods.today()
    picked = runstate.daily_boon[1] if runstate.daily_boon and runstate.daily_boon[0] == mods.day_key(day) else None
    pair = mods.daily_pair(day)
    tomorrow = mods.daily_pair(day + datetime.timedelta(days=1))
    buttons = "".join(_button(f"daily:{b}", _boon_text(b), pressed=(b == picked)) for b in pair)
    now = f"Today's perk: {mods.DAILY_BOONS[picked]['label']}. You can swap it any time today." if picked else "Pick one, or neither; it only lasts today."
    soon = " or ".join(mods.DAILY_BOONS[b]["label"] for b in tomorrow)
    return (
        '<p class="meter-label">Daily perk</p>'
        f'<p class="comparison-message">{html.escape(now)}</p><div class="modes-row">{buttons}</div>'
        f'<p class="comparison-message">Tomorrow\'s pair: {html.escape(soon)}.</p>'
    )


def crate_html():
    shelf = "".join(
        f'<span class="crate-shelf-item{" crate-pop" if runstate.crate_opening == p else ""}" title="{html.escape(CRATE_PRIZES[p]["label"])}"'
        f' aria-label="{html.escape(CRATE_PRIZES[p]["label"])}">{CRATE_PRIZES[p]["glyph"]}</span>'
        for p in COSMETIC_ORDER if p in runstate.crate_shelf
    )
    missing = [CRATE_PRIZES[p]["label"] for p in COSMETIC_ORDER if p not in runstate.crate_shelf]
    parts = ['<p class="meter-label">Certification crate</p>']
    parts.append(f'<p class="comparison-message">{shelf_summary()}. {"Still to find: " + ", ".join(missing) + "." if missing else "The shelf is complete."}</p>')
    if shelf:
        parts.append(f'<p class="crate-shelf" aria-hidden="true">{shelf}</p>')
    if runstate.sandbox_active:
        parts.append('<p class="comparison-message">Crates stay shut in the practice sandbox.</p>')
    elif crate_ready():
        buttons = "".join(
            _button(f"crate:{p}", f"{CRATE_PRIZES[p]['glyph']} {CRATE_PRIZES[p]['label']}: {CRATE_PRIZES[p]['hint']}")
            for p in crate_offer()
        )
        parts.append(f'<p class="comparison-message">Your certified farm earned a crate. Choose one of the three prizes inside:</p><div class="modes-row">{buttons}</div>')
    elif runstate.farm.crate_taken:
        parts.append('<p class="comparison-message">This farm\'s crate is open. Every certified farm earns one.</p>')
    else:
        parts.append('<p class="comparison-message">Every certified farm earns a crate with three prizes to choose from, shown before you open it.</p>')
    return "".join(parts)


def ladder_html():
    held, total = ladder_counts()
    rows = []
    for challenge in CHALLENGES:
        best = runstate.challenge_medals.get(challenge["id"], 0)
        status = challenge_status(challenge["id"])
        rows.append(
            f'<li><strong>{html.escape(challenge["label"])}</strong> '
            f'<span aria-label="best medal: {MEDALS[best]}">{MEDAL_GLYPHS[best]} {MEDALS[best]}</span>'
            f'<br>{html.escape(challenge["goal"])}<br><em>This farm: {html.escape(status["text"])}</em></li>'
        )
    note = "" if ladder_eligible() else '<p class="comparison-message">This farm uses custom rules, a starting loadout or the sandbox, so it earns no medals.</p>'
    return (
        '<p class="meter-label">Challenge ladder</p>'
        f'<p class="comparison-message">Trophy shelf: {held} of {total} challenges have a medal. Medals are kept for good.</p>'
        f'<ul class="modes-list">{"".join(rows)}</ul>{note}'
    )


def _trend(kind, farm):
    now = mods.effective_price(kind, farm)
    ahead = mods.market_price(kind, farm.round_number + 1, farm)
    return "rising" if ahead > now + 0.005 else ("falling" if ahead < now - 0.005 else "steady")


def market_html():
    farm = runstate.farm
    parts = ['<p class="meter-label">Commodity prices (optional)</p>', _checkbox("toggle:commodities", "Trade commodities: meat, dairy and eggs follow a price cycle", farm.commodities_enabled)]
    if farm.commodities_enabled:
        rows = []
        for kind in mods.COMMODITY_ORDER:
            spec = mods.COMMODITIES[kind]
            market = mods.market_price(kind, farm.round_number, farm)
            coming = ", ".join(f"{mods.market_price(kind, farm.round_number + n, farm):.2f}" for n in (1, 2, 3))
            contract = farm.contracts.get(kind)
            if contract:
                deal = f"Contract: locked at {contract[0]:.2f} for {contract[1]} more round{'s' if contract[1] != 1 else ''}."
                action = ""
            else:
                deal = "No contract."
                action = _button(f"contract:{kind}", f"Lock {spec['label'].lower()} at {market:.2f} for {mods.CONTRACT_ROUNDS} rounds")
            rows.append(
                f'<li>{spec["glyph"]} <strong>{spec["label"]}</strong>: market {market:.2f} ({_trend(kind, farm)}), next three rounds {coming}. {deal} {action}</li>'
            )
        parts.append(f'<ul class="modes-list">{"".join(rows)}</ul>')
        parts.append(f'<p class="comparison-message">Prices multiply that part of your income (meat and dairy are half the herd each, eggs are the flock). Income this round is x{farm.income_breakdown()["commodity"]:.3f}. A bad season raises prices a little; a plant-demand surge lowers meat and dairy and lifts eggs. A contract keeps today\'s price whatever the market does.</p>')
    return "".join(parts)


def disaster_html():
    farm = runstate.farm
    parts = ['<p class="meter-label">Disasters (optional)</p>', _checkbox("toggle:disasters", "Disasters: a telegraphed setback every 6 rounds from round 8", farm.disasters_enabled)]
    if farm.disasters_enabled:
        forecast = mods.disaster_forecast(farm.round_number)
        if forecast is None:
            kind, hit_round = mods.next_disaster(farm.round_number)
            parts.append(f'<p class="comparison-message">All quiet. The next disaster is shown 2 rounds before it hits (round {hit_round}).</p>')
        else:
            kind, away = forecast
            spec = mods.DISASTER_BY_ID[kind]
            when = "when you advance this round" if away == 0 else ("at the end of next round" if away == 1 else "in 2 rounds")
            shielded = mods.disaster_blunted(kind, farm)
            parts.append(
                f'<p class="comparison-message" role="status"><strong>{spec["glyph"]} {spec["label"]}</strong> hits {when}. {html.escape(spec["text"])} '
                f'Blunted by: {html.escape(spec["shield"])} {"You are covered: it will do nothing." if shielded else "You are not covered yet."}</p>'
            )
        parts.append(f'<p class="comparison-message">Disasters so far: {farm.disaster_hits} hit, {farm.disaster_blunts} blunted. A disaster only trims one round\'s income; it never takes cows or funds you hold.</p>')
    return "".join(parts)


def map_html():
    farm = runstate.farm
    tools = "".join(
        _button(f"tool:{k}", f"{PLOT_KINDS[k]['glyph']} {PLOT_KINDS[k]['label']} ({PLOT_KINDS[k]['cost']})", pressed=(runstate.map_tool == k), title=PLOT_KINDS[k]["text"])
        for k in PLOT_ORDER
    ) + _button("tool:clear", "Clear a plot (refund)", pressed=(runstate.map_tool == "clear"))
    linked, cleaned = set(linked_paddocks(farm)), set(cleaned_sheds(farm))
    cells = []
    for r in range(MAP_ROWS):
        for c in range(MAP_COLS):
            kind = kind_at(farm, r, c)
            if kind is None:
                label, glyph = f"Row {r + 1}, column {c + 1}: empty", "\u00B7"
            else:
                extra = " (linked)" if (r, c) in linked else (" (cleaned)" if (r, c) in cleaned else "")
                label, glyph = f"Row {r + 1}, column {c + 1}: {PLOT_KINDS[kind]['label']}{extra}", PLOT_KINDS[kind]["glyph"]
            mark = "*" if (r, c) in linked or (r, c) in cleaned else ""
            cells.append(f'<button type="button" class="map-plot" data-act="plot:{r},{c}" aria-label="{html.escape(label, quote=True)}" title="{html.escape(label, quote=True)}">{glyph}{mark}</button>')
    herd, birds = housed_units(farm)
    summary = (
        f"Housed: {herd} of {farm.herd_size} herd units and {birds} of {farm.poultry_size} birds. Income from housing {map_income_bonus(farm):+.1f} a round, "
        f"methane from links {-map_methane_cut(farm):+.1f} a round. A * marks a plot with a link or a filter beside it."
    )
    return (
        '<p class="meter-label">Ranch expansion map</p>'
        '<p class="comparison-message">Pick a plot type, then a square. A pipe beside a paddock links it; a biofilter beside a shed cleans it.</p>'
        f'<div class="modes-row">{tools}</div>'
        f'<div class="map-grid" role="group" aria-label="Ranch map, {MAP_ROWS} rows of {MAP_COLS} plots">{"".join(cells)}</div>'
        f'<p class="comparison-message">{html.escape(summary)}</p>'
    )


def mix_html():
    """F-8: the work split box. Nothing is offered until poultry is unlocked."""
    farm = runstate.farm
    if runstate.sandbox_active or not (farm.poultry_unlocked() or farm.mix):
        return ""
    head = (
        '<p class="meter-label">Work split</p>'
        f'<label class="modes-check"><input type="checkbox" data-act="toggle:mix" {"checked" if farm.mix else ""}> '
        'Split the team\'s time between beef and dairy, poultry and the plant-based line</label>'
    )
    if not farm.mix:
        return head
    rows = segment_rows(farm, WELFARE_MAX)
    bars = ""
    for key, label in (("income", "Income"), ("methane", "Methane")):
        total = sum(max(0.0, row[key]) for row in rows) or 1.0
        spans = "".join(f'<span class="mix-seg mix-seg--{row["segment"]}" style="width:{max(0.0, row[key]) / total * 100:.1f}%"></span>' for row in rows)
        bars += f'<p class="mix-bar-label">{label}</p><div class="mix-bar" aria-hidden="true">{spans}</div>'
    controls = body = ""
    for row in rows:
        buttons = "".join(
            f'<button type="button" class="secondary mix-step" data-act="mix:{row["segment"]}:{step}" aria-label="{words} time on {row["label"]}">{sign}</button>'
            for step, sign, words in (("-1", "\u2212", "Less"), ("+1", "+", "More"))
        )
        key_box = f'<span class="mix-key mix-seg--{row["segment"]}" aria-hidden="true"></span>'
        controls += f'<p class="mix-control"><span>{key_box}{row["label"]}: <strong>{row["share"]}%</strong></span> {buttons}</p>'
        body += (
            f'<tr><th scope="row">{key_box}{row["label"]}</th>'
            f'<td>{row["income"]:.1f}</td><td>{row["methane"]:.1f}</td><td>{row["care"]:.0f}</td></tr>'
        )
    return head + controls + bars + (
        '<div class="mix-scroll"><table class="mix-table"><caption>Each segment per round, before farm-wide bonuses and pressure</caption>'
        '<thead><tr><th scope="col">Segment</th><th scope="col">Income</th><th scope="col">Methane</th>'
        f'<th scope="col">Care</th></tr></thead><tbody>{body}</tbody></table></div>'
        '<p class="comparison-message">More time means more output (and, for animals, more methane). Time on the plant-based line only '
        'counts once some of the herd has pivoted. Care is shown for comparison; your welfare score does not change.</p>'
    )


def render_modes():
    """Redraws every box in #modes-panel, the rival strip and any new medal or rival win. Runs from render()."""
    for medal_text in update_medals():
        _display_milestone_toast("\U0001F3C6 " + medal_text)
    for name in update_rival_wins():
        _display_milestone_toast(f"\U0001F3C1 You are ahead of {name} on funds and methane.")
    render_rivals()
    document.getElementById("mix-box").innerHTML = mix_html()
    document.getElementById("daily-box").innerHTML = daily_html()
    document.getElementById("crate-box").innerHTML = crate_html()
    document.getElementById("ladder-box").innerHTML = ladder_html()
    document.getElementById("market-box").innerHTML = market_html()
    document.getElementById("disaster-box").innerHTML = disaster_html()
    document.getElementById("map-box").innerHTML = map_html()
    document.getElementById("challenge-line").innerText = challenge_line(runstate.farm)
    runstate.crate_opening = None
