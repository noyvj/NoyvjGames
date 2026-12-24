"""G-7: the run report. One standalone SVG poster (plain attributes, light colours, so it prints and saves as a PNG
unchanged) with the three region graphs, the temperature saved, the best region and the top lines of the scientist's
log, plus the same facts as plain text for a screen reader. The page (run-report.js) shows it, prints it and saves it."""

import json
import textwrap

from thaw_bridge import _escape
from thaw_model import average_saved, deg, region, region_b, region_c
from thaw_presets import best_region_message
from thaw_sciencelog import science_log

POSTER_W = 720
POSTER_H = 456
REPORT_LOG_LINES = 3
REPORT_LINE_CHARS = 96
_REPORT_REGIONS = (("A", region), ("B", region_b), ("C", region_c))
_LINE_COLOURS = {"A": "#1d5fd1", "B": "#c2410c", "C": "#15803d"}


def report_log_lines():
    """The lines the poster quotes: pinned entries first, then the newest ones, REPORT_LOG_LINES in all."""
    picked = [e for e in science_log if e.get("pinned")][:REPORT_LOG_LINES]
    for entry in reversed(science_log):
        if len(picked) >= REPORT_LOG_LINES:
            break
        if entry not in picked:
            picked.append(entry)
    picked.sort(key=lambda e: science_log.index(e))
    return [
        textwrap.shorten(f"Round {e.get('round', 0)}, Region {e.get('region', '?')}: {e.get('text', '')}",
                         REPORT_LINE_CHARS, placeholder="...")
        for e in picked
    ]


def _chart(label, r, x, y, w, h, top):
    """One region's temperature curve in its own box; every box shares the same vertical scale `top`."""
    history = [float(r.start_temperature)] + [float(v) for v in r.temperature_history]
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" stroke="#c5ccd8"/>']
    if len(history) < 3:
        parts.append(f'<text x="{x + w / 2:.0f}" y="{y + h / 2:.0f}" text-anchor="middle" font-size="13" fill="#5b6475">No rounds played yet</text>')
    else:
        step = (w - 16) / (len(history) - 1)
        pts = " ".join(
            f"{x + 8 + i * step:.1f},{y + h - 8 - (max(0.0, v) / top) * (h - 16):.1f}" for i, v in enumerate(history)
        )
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{_LINE_COLOURS[label]}" stroke-width="2.5" stroke-linejoin="round"/>')
    parts.append(
        f'<text x="{x}" y="{y + h + 20}" font-size="14" font-weight="bold" fill="#1b2230">Region {label}: '
        f'{_escape(deg(r.temperature, plus=True))}</text>'
    )
    return "".join(parts)


def report_summary():
    """The poster's facts as plain sentences (the screen-reader text and the PNG's alt text)."""
    played = max(0, region.round_number - 1)
    saved = max(0.0, average_saved())
    lines = [
        f"Thaw run report after {played} round{'' if played == 1 else 's'}.",
        f"Temperature saved against no action, averaged over Regions A to C: {deg(saved)}.",
        " ".join(f"Region {label} ends at {deg(r.temperature, plus=True)}." for label, r in _REPORT_REGIONS),
        best_region_message(),
    ]
    quoted = report_log_lines()
    if quoted:
        lines.append("From the scientist's log: " + " ".join(quoted))
    return " ".join(lines)


def run_report_svg():
    played = max(0, region.round_number - 1)
    saved = max(0.0, average_saved())
    top = max([0.1] + [float(v) for _l, r in _REPORT_REGIONS for v in r.temperature_history])
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {POSTER_W} {POSTER_H}" width="{POSTER_W}" '
        f'height="{POSTER_H}" role="img" font-family="Helvetica, Arial, sans-serif">',
        "<title>Thaw run report</title>",
        f"<desc>{_escape(report_summary())}</desc>",
        f'<rect width="{POSTER_W}" height="{POSTER_H}" fill="#f4f7fb"/>',
        f'<rect x="8" y="8" width="{POSTER_W - 16}" height="{POSTER_H - 16}" fill="none" stroke="#9fb0cc" stroke-width="2"/>',
        '<text x="28" y="48" font-size="28" font-weight="bold" fill="#1b2230">Thaw: run report</text>',
        f'<text x="28" y="72" font-size="14" fill="#5b6475">{played} round{"" if played == 1 else "s"} played, three managed regions</text>',
        f'<text x="28" y="118" font-size="34" font-weight="bold" fill="#1d5fd1">{_escape(deg(saved))} saved</text>',
        '<text x="28" y="140" font-size="13" fill="#5b6475">average over Regions A to C, against the same trajectory with no action</text>',
    ]
    box_w, gap, y, h = 208, 18, 158, 110
    for i, (label, r) in enumerate(_REPORT_REGIONS):
        out.append(_chart(label, r, 28 + i * (box_w + gap), y, box_w, h, top))
    out.append('<text x="28" y="320" font-size="14" font-weight="bold" fill="#1b2230">Best region</text>')
    for i, row in enumerate(textwrap.wrap(best_region_message(), 100)[:2]):
        out.append(f'<text x="28" y="{340 + i * 18}" font-size="13" fill="#1b2230">{_escape(row)}</text>')
    out.append('<text x="28" y="384" font-size="14" font-weight="bold" fill="#1b2230">From the scientist\'s log</text>')
    quoted = report_log_lines() or ["Nothing logged yet."]
    for i, row in enumerate(quoted):
        out.append(f'<text x="28" y="{402 + i * 15}" font-size="12" fill="#3b4558">{_escape(row)}</text>')
    out.append(f'<text x="{POSTER_W - 28}" y="48" text-anchor="end" font-size="12" fill="#5b6475">noyvj.github.io/NoyvjGames/games/thaw</text>')
    out.append("</svg>")
    return "".join(out)


def run_report():
    """What the page reads by name: {"svg", "summary"} as a JSON string."""
    return json.dumps({"svg": run_report_svg(), "summary": report_summary()})
