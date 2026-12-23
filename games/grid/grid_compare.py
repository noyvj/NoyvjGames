"""Compare two runs (FY-1): save the run you are playing as A or B and lay their trend graphs over each other.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A saved run is a copy of the per-round numbers (clean share, emissions, funds, demand) with its starting scenario and
grade, kept in this browser (`grid_compare_runs_v1`), never in a save. A is drawn solid with round markers and B dashed
with square markers, so the two never rely on colour. The panel reads the run; it never changes it.
"""

import json
from html import escape

from js import document

import grid_runstate as runstate
from grid_rules import SCENARIOS
from grid_career_data import _career_storage
from grid_ui import action_of, button, panel_open, set_html

COMPARE_STORAGE_KEY = "grid_compare_runs_v1"
COMPARE_SLOTS = ("A", "B")
COMPARE_MAX_POINTS = 60
COMPARE_MIN_ROUNDS = 2
COMPARE_METRICS = {
    "clean": ("Clean share", "%"), "emissions": ("Emissions", ""), "funds": ("Funds", ""), "demand": ("Demand", ""),
}
COMPARE_WIDTH = 280
COMPARE_HEIGHT = 90


def _series(values, scale=1.0):
    """[[round, value], ...] thinned to COMPARE_MAX_POINTS points, always keeping the first and the last round."""
    points = [[i + 1, round(float(v) * scale, 1)] for i, v in enumerate(values)]
    if len(points) <= COMPARE_MAX_POINTS:
        return points
    step = (len(points) - 1) / (COMPARE_MAX_POINTS - 1)
    return [points[round(i * step)] for i in range(COMPARE_MAX_POINTS)]


def run_record(state):
    """The run being played as a comparison record, or None before it has two rounds."""
    rounds = len(state.clean_fraction_log)
    if rounds < COMPARE_MIN_ROUNDS:
        return None
    label = "Custom scenario" if state.custom_scenario else SCENARIOS[state.scenario]["label"]
    series = {"clean": _series(state.clean_fraction_log, 100.0)}
    for key, values in (("emissions", state.emissions_history), ("funds", state.funds_history), ("demand", state.demand_history)):
        if len(values) == rounds:  # a save from before these were kept has a shorter list: leave the metric out
            series[key] = _series(values)
    return {
        "scenario": label, "rounds": rounds, "score": round(state.score(), 1),
        "grade": state.benchmark_grade() or "F", "series": series,
    }


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) > 10 ** 12:
        return None
    return value


def clean_record(raw):
    """A checked record from browser storage, or None."""
    if not isinstance(raw, dict) or not isinstance(raw.get("series"), dict):
        return None
    rounds, score = _number(raw.get("rounds")), _number(raw.get("score"))
    if rounds is None or score is None or rounds < COMPARE_MIN_ROUNDS:
        return None
    series = {}
    for key in COMPARE_METRICS:
        points = raw["series"].get(key)
        if not isinstance(points, list) or not 1 < len(points) <= COMPARE_MAX_POINTS:
            continue
        if all(isinstance(p, list) and len(p) == 2 and _number(p[0]) is not None and _number(p[1]) is not None for p in points):
            series[key] = [[int(p[0]), float(p[1])] for p in points]
    if not series:
        return None
    grade = raw.get("grade")
    return {
        "scenario": str(raw.get("scenario", "Run"))[:40], "rounds": int(rounds), "score": float(score),
        "grade": grade if grade in ("A", "B", "C", "D", "F") else "F", "series": series,
    }


def load_compare():
    """{"A": record or None, "B": record or None}. Never raises."""
    out = {slot: None for slot in COMPARE_SLOTS}
    storage = _career_storage()
    if storage is None:
        return out
    try:
        raw = json.loads(storage.getItem(COMPARE_STORAGE_KEY) or "{}")
    except Exception:  # noqa: BLE001 -- private mode / corrupt JSON: nothing saved
        return out
    if isinstance(raw, dict):
        for slot in COMPARE_SLOTS:
            out[slot] = clean_record(raw.get(slot))
    return out


def save_compare(records):
    storage = _career_storage()
    if storage is None:
        return False
    try:
        storage.setItem(COMPARE_STORAGE_KEY, json.dumps(records))
        return True
    except Exception:  # noqa: BLE001 -- a refused write must never break play
        return False


def overlay_svg(records, metric):
    """Both runs' lines on one scale (rounds along the bottom). "" when neither saved run has this metric."""
    lines = {slot: rec["series"][metric] for slot, rec in records.items() if rec and metric in rec["series"]}
    if not lines:
        return ""
    values = [p[1] for points in lines.values() for p in points]
    low, high = (0.0, 100.0) if metric == "clean" else (min(values), max(values))
    last_round = max(p[0] for points in lines.values() for p in points)
    span = (high - low) or 1.0

    def place(point):
        x = 6 + (COMPARE_WIDTH - 12) * (point[0] - 1) / max(1, last_round - 1)
        y = COMPARE_HEIGHT - 6 - (COMPARE_HEIGHT - 12) * (point[1] - low) / span
        return x, y

    unit = COMPARE_METRICS[metric][1]
    parts = [
        f'<text x="6" y="8" class="compare-scale">{high:.0f}{unit}</text>',
        f'<text x="6" y="{COMPARE_HEIGHT - 1}" class="compare-scale">{low:.0f}{unit}</text>',
    ]
    for slot, points in lines.items():
        placed = [place(p) for p in points]
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in placed)
        parts.append(f'<polyline points="{path}" class="compare-line compare-line--{slot.lower()}" />')
        for point, (x, y) in zip(points, placed):
            title = f"<title>Run {slot}, round {point[0]}: {point[1]:.0f}{unit}</title>"
            shape = (
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2"' if slot == "A"
                else f'<rect x="{x - 2:.1f}" y="{y - 2:.1f}" width="4" height="4"'
            )
            end = "circle" if slot == "A" else "rect"
            parts.append(f'{shape} class="compare-point compare-point--{slot.lower()}">{title}</{end}>')
    name = COMPARE_METRICS[metric][0]
    return (
        f'<svg viewBox="0 0 {COMPARE_WIDTH} {COMPARE_HEIGHT}" class="compare-svg" role="img" '
        f'aria-label="{name} of saved runs A and B by round">{"".join(parts)}</svg>'
    )


def compare_table_html(records, metric):
    """The same comparison in numbers: start, end, rounds, grade, score."""
    unit = COMPARE_METRICS[metric][1]
    rows = []
    for slot in COMPARE_SLOTS:
        rec = records[slot]
        if rec is None:
            continue
        points = rec["series"].get(metric)
        first = f"{points[0][1]:.0f}{unit}" if points else "-"
        last = f"{points[-1][1]:.0f}{unit}" if points else "-"
        rows.append(
            f'<tr><th scope="row">{slot}</th><td>{escape(rec["scenario"])}</td><td>{rec["rounds"]}</td><td>{first}</td>'
            f"<td>{last}</td><td>{rec['grade']}</td><td>{rec['score']:.0f}</td></tr>"
        )
    if not rows:
        return ""
    return (
        f'<div class="chart-table-wrap"><table class="chart-table"><caption>{COMPARE_METRICS[metric][0]} of each saved run</caption>'
        '<thead><tr><th scope="col">Run</th><th scope="col">Start</th><th scope="col">Rounds</th><th scope="col">First</th>'
        '<th scope="col">Last</th><th scope="col">Grade</th><th scope="col">Clean score</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def compare_text(records, metric):
    """One plain sentence on how the two runs ended, for this metric."""
    a, b = records["A"], records["B"]
    if not a or not b:
        return "Save a run as A and another as B to see them side by side."
    if metric not in a["series"] or metric not in b["series"]:
        return "One of the saved runs has no numbers for this measure."
    end_a, end_b = a["series"][metric][-1][1], b["series"][metric][-1][1]
    name, unit = COMPARE_METRICS[metric]
    if abs(end_a - end_b) < 0.5:
        return f"{name}: A and B end level."
    more = "A" if end_a > end_b else "B"
    return f"{name}: A ends at {end_a:.0f}{unit}, B at {end_b:.0f}{unit} ({more} is higher)."


def body_html(records, metric, can_save):
    buttons = []
    for slot in COMPARE_SLOTS:
        buttons.append(button(f"save-{slot}", f"Save this run as {slot}", not can_save))
        buttons.append(button(f"clear-{slot}", f"Clear {slot}", records[slot] is None))
    choices = "".join(
        button(f"metric-{key}", label, extra=f' aria-pressed="{"true" if key == metric else "false"}"')
        for key, (label, _unit) in COMPARE_METRICS.items()
    )
    held = " ".join(
        f"Run {slot}: {escape(rec['scenario'])}, {rec['rounds']} rounds." if rec else f"Run {slot}: empty."
        for slot, rec in records.items()
    )
    legend = '<p class="comparison-message">A: solid line, round markers. B: dashed line, square markers.</p>'
    chart = overlay_svg(records, metric)
    return (
        f'<p class="comparison-message">{held} Saved runs stay in this browser and are not part of a save.</p>'
        f'<div class="panel-buttons">{"".join(buttons)}</div><div class="panel-buttons" role="group" aria-label="Measure">{choices}</div>'
        f'<div class="compare-graph">{chart}</div>{legend if chart else ""}{compare_table_html(records, metric)}'
        f'<p class="comparison-message" role="status">{escape(runstate.compare_message or compare_text(records, metric))}</p>'
    )


def render_compare():
    records = load_compare()
    held = sum(1 for rec in records.values() if rec)
    document.getElementById("compare-summary").innerText = f"Compare two runs: {held} saved" if held else "Compare two runs"
    if panel_open("compare-panel"):
        set_html("compare-body", body_html(records, runstate.compare_metric, run_record(runstate.state) is not None))


def on_compare_click(event=None):
    """A delegated click inside the panel: pick a measure, save the run as A or B, or clear a slot."""
    action = action_of(event)
    if not action:
        return
    verb, _, rest = action.partition("-")
    if verb == "metric" and rest in COMPARE_METRICS:
        runstate.compare_metric = rest
        runstate.compare_message = ""
    elif verb in ("save", "clear") and rest in COMPARE_SLOTS:
        records = load_compare()
        if verb == "save":
            record = run_record(runstate.state)
            if record is None:
                return
            records[rest] = record
            done = f"Saved this run as {rest}."
        else:
            records[rest] = None
            done = f"Cleared run {rest}."
        runstate.compare_message = done if save_compare(records) else "This browser would not keep it."
    render_compare()
