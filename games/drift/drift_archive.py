"""I-1 Region Archive: every run that reaches the end of round 50 is kept in this browser (name, difficulty, band, the
net-positive round, return on investment, where the money went, the wellbeing curve) and up to three can be laid over each
other on one chart. Per-browser, like the run history and the collection: never part of a save."""

import json
from html import escape

import drift_runstate as runstate
from drift_collection import COLLECTION_EXTRA_HTML, RUN_BANKED_HOOKS, _run_token
from drift_model_region import region
from drift_pages import _read_local_storage_item, _write_local_storage_item
from drift_rules import (
    CAPACITY_LABEL, INVEST_COST, REGION_NAME_MAX_LENGTH, SPEND_KEYS, _finite_number, _small_int, is_custom_id,
)
from drift_tiers import current_tier_id, tier_name
from drift_trendgraph import wellbeing_band

ARCHIVE_STORAGE_KEY = "drift_archive_v1"
ARCHIVE_MAX = 12
ARCHIVE_COMPARE_MAX = 3
ARCHIVE_CURVE_MAX_POINTS = 50
ARCHIVE_BANDS = ("Struggling", "Managing", "Thriving", "Model Region")
SPEND_LABEL = dict(CAPACITY_LABEL, policy="Policies", realloc="Reallocation", community="Community Spaces")
LINE_NAMES = ("A", "B", "C")  # each compared run also differs by line style, never by colour alone
CHART_WIDTH = 300
CHART_HEIGHT = 120


def _clean_entry(raw):
    """A well-formed archive entry from anything, or None."""
    if not isinstance(raw, dict) or not isinstance(raw.get("token"), str):
        return None
    curve = raw.get("curve")
    if not isinstance(curve, list) or not (1 <= len(curve) <= ARCHIVE_CURVE_MAX_POINTS):
        return None
    points = [_finite_number(v, None) for v in curve]
    if any(v is None or v > 100 for v in points):
        return None
    spend = raw.get("spend")
    spend = spend if isinstance(spend, dict) else {}
    net = raw.get("net_positive")
    name = raw.get("name")
    difficulty = raw.get("difficulty")
    return {
        "token": raw["token"][:80],
        "name": name[:REGION_NAME_MAX_LENGTH] if isinstance(name, str) else "",
        "difficulty": difficulty[:20] if isinstance(difficulty, str) else "Custom mix",
        "round": raw["round"] if _small_int(raw.get("round"), 1) else 50,
        "band": raw.get("band") if raw.get("band") in ARCHIVE_BANDS else "Struggling",
        "net_positive": net if _small_int(net, 1) else None,
        "roi": round(_finite_number(raw.get("roi"), 0.0), 2),
        "spend": {key: round(_finite_number(spend.get(key), 0.0), 1) for key in SPEND_KEYS},
        "curve": [round(v, 1) for v in points],
        **_clean_guide(raw),
    }


def _clean_guide(raw):
    """GI-28: the run's build order ([housing, services, infrastructure] buys per round) and its Thriving round, when the
    entry has them (runs archived before the mentor guide do not)."""
    out = {}
    build = raw.get("build")
    if (isinstance(build, list) and 0 < len(build) <= ARCHIVE_CURVE_MAX_POINTS
            and all(isinstance(r, list) and len(r) == 3 and all(_small_int(n, 0) for n in r) for r in build)):
        out["build"] = [list(r) for r in build]
    thriving = raw.get("thriving")
    if _small_int(thriving, 1):
        out["thriving"] = thriving
    return out


def _clean_archive(raw):
    entries = [_clean_entry(entry) for entry in raw] if isinstance(raw, list) else []
    return [entry for entry in entries if entry is not None][-ARCHIVE_MAX:]


def _load_archive():
    raw = _read_local_storage_item(ARCHIVE_STORAGE_KEY)
    if not raw:
        return []
    try:
        return _clean_archive(json.loads(raw))
    except (ValueError, TypeError):
        return []


archive = _load_archive()


def archive_entry(completed_round):
    """The record of the live region as a finished run."""
    score = region.wellbeing_score()
    curve = list(region.wellbeing_log[-ARCHIVE_CURVE_MAX_POINTS:])
    return {
        "token": _run_token(), "name": region.region_name, "difficulty": tier_name(current_tier_id()),
        "round": completed_round, "band": wellbeing_band(score), "net_positive": region.net_positive_round,
        "roi": round(region.investment_roi() or 0.0, 2), "spend": dict(region.spend_by_type), "curve": curve,
        **({} if is_custom_id(region.atlas_region) else {"thriving": region.thriving_round, "build": build_order()}),
    }


def build_order():
    """Buys per round, read from the ledger (only while it still reaches back to round 1)."""
    rows = region.ledger[:ARCHIVE_CURVE_MAX_POINTS]
    if not rows or rows[0]["round"] != 1:
        return []
    buys = [[max(0, int(round(row[t] / INVEST_COST[t]))) for t in ("housing", "services", "infrastructure")] for row in rows]
    # DR-5: modular and permanent homes cost other amounts, so those rounds are counted from the decision log.
    log = region.decision_log
    homes_rounds = {e[0] for e in log if e[1] in ("modular", "permanent")}
    for row, counts in zip(rows, buys):
        if row["round"] in homes_rounds:
            counts[0] = sum(e[3] for e in log if e[0] == row["round"] and (
                e[1] in ("modular", "permanent") or (e[1] == "invest" and e[2] == "housing")))
    return buys


def bank_run(completed_round):
    """Adds the finished run to the archive (once per run) and stores it. Returns True when it was added."""
    entry = _clean_entry(archive_entry(completed_round))
    if entry is None or any(old["token"] == entry["token"] for old in archive):
        return False
    archive.append(entry)
    del archive[:-ARCHIVE_MAX]
    _write_local_storage_item(ARCHIVE_STORAGE_KEY, json.dumps(archive))
    return True


def spend_split_text(entry):
    total = sum(entry["spend"].values())
    if total <= 0:
        return "nothing spent"
    parts = sorted(((share, key) for key, share in entry["spend"].items() if share > 0), reverse=True)
    return ", ".join(f"{SPEND_LABEL[key]} {share / total * 100:.0f}%" for share, key in parts)


def entry_title(entry):
    return entry["name"] or "Unnamed region"


def selected_entries():
    chosen = [e for token in runstate.archive_selected for e in archive if e["token"] == token]
    return chosen[:ARCHIVE_COMPARE_MAX]


def archive_chart_svg(entries):
    """Up to three wellbeing curves on one 0 to 100 chart, laid over each other from round 1. Each line has its own dash
    pattern and letter, and the legend underneath states each run's final score, so no colour is needed to tell them apart."""
    if not entries:
        return ""
    longest = max(len(e["curve"]) for e in entries)
    lines = []
    for index, entry in enumerate(entries):
        xs = [i * (CHART_WIDTH / max(1, longest - 1)) for i in range(len(entry["curve"]))]
        ys = [CHART_HEIGHT - (v / 100.0) * CHART_HEIGHT for v in entry["curve"]]
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        lines.append(f'<polyline points="{points}" class="archive-line archive-line--{index}" />')
        lines.append(
            f'<text x="{xs[-1]:.1f}" y="{max(10.0, ys[-1] - 3):.1f}" class="archive-line-label" text-anchor="end">{LINE_NAMES[index]}</text>'
        )
    summary = "; ".join(
        f"{LINE_NAMES[i]}: {escape(entry_title(e))}, final wellbeing {e['curve'][-1]:.0f}" for i, e in enumerate(entries)
    )
    return (
        f'<svg class="archive-chart" viewBox="0 0 {CHART_WIDTH} {CHART_HEIGHT}" role="img" '
        f'aria-label="Wellbeing by round, 0 to 100, for the compared runs. {summary}" preserveAspectRatio="none">'
        f'<line x1="0" y1="{CHART_HEIGHT / 2}" x2="{CHART_WIDTH}" y2="{CHART_HEIGHT / 2}" class="archive-grid" />'
        + "".join(lines) + "</svg>"
    )


def archive_html():
    """The Region Archive section of the Collection panel."""
    if not archive:
        return (
            '<p class="meter-label">Region Archive</p><p class="collection-locked">Nothing archived yet. A region is kept here '
            "when it finishes round 50: its name, difficulty, band, the round it turned net-positive, return on investment, where "
            "the money went and its wellbeing curve, so you can lay up to three curves over each other.</p>"
        )
    chosen = selected_entries()
    items = []
    for entry in archive:
        picked = entry in chosen
        net = f"net-positive at round {entry['net_positive']}" if entry["net_positive"] else "not yet net-positive"
        label = f"{escape(entry_title(entry))}, {escape(entry['difficulty'])}: {entry['band']}"
        items.append(
            f"<li><strong>{label}</strong> (round {entry['round']}, wellbeing {entry['curve'][-1]:.0f}). {net}; return "
            f"{entry['roi']:.1f} per fund invested. Spent: {spend_split_text(entry)}. "
            f'<button type="button" class="secondary" data-act="archive:pick:{archive.index(entry)}" '
            f'aria-pressed="{"true" if picked else "false"}">{"Remove from chart" if picked else "Compare on chart"}</button></li>'
        )
    legend = "".join(
        f'<li><span class="archive-key archive-key--{i}" aria-hidden="true"></span> {LINE_NAMES[i]}: {escape(entry_title(e))} ({escape(e["difficulty"])}), '
        f"final wellbeing {e['curve'][-1]:.0f} after {len(e['curve'])} rounds</li>"
        for i, e in enumerate(chosen)
    )
    chart = ""
    if chosen:
        chart = archive_chart_svg(chosen) + f'<ul class="archive-legend">{legend}</ul>'
    else:
        chart = f'<p class="collection-locked">Pick up to {ARCHIVE_COMPARE_MAX} runs to lay their wellbeing curves over each other.</p>'
    return (
        f'<p class="meter-label">Region Archive ({len(archive)} of {ARCHIVE_MAX} kept)</p>'
        f'<ul class="collection-list">{"".join(items)}</ul>{chart}'
    )


def archive_action(arg):
    """The action behind a Compare button ("pick:<index>"): the sentence to announce, or "" when nothing changed."""
    verb, _, index = arg.partition(":")
    if verb != "pick" or not index.isdigit() or int(index) >= len(archive):
        return ""
    entry = archive[int(index)]
    selected = list(runstate.archive_selected)
    if entry["token"] in selected:
        selected.remove(entry["token"])
        message = f"{entry_title(entry)} removed from the chart."
    else:
        selected.append(entry["token"])
        selected = selected[-ARCHIVE_COMPARE_MAX:]  # a fourth pick replaces the oldest
        message = f"{entry_title(entry)} added to the chart as line {LINE_NAMES[selected.index(entry['token'])]}."
    runstate.archive_selected = selected
    return message


RUN_BANKED_HOOKS.append(bank_run)
COLLECTION_EXTRA_HTML.append(archive_html)
