"""R4-PI-12: the wave physics bench: stack a tide wave and a surge wave and see why they combine."""

import math

from tide_keep import keep_add, keep_ids, note, section

WAVE_BENCH = {"tries": 0, "best": None}
_KINDS = ("in step", "partly in step", "opposite")


def wave_stack(tide_m, surge_m, phase_deg):
    """Two equal-period waves add as vectors: sqrt(a^2 + b^2 + 2ab cos(phase)), in metres."""
    return round(math.sqrt(max(0.0, tide_m ** 2 + surge_m ** 2 + 2 * tide_m * surge_m * math.cos(math.radians(phase_deg)))), 2)


def wave_bench_text(tide_m, surge_m, phase_deg):
    peak = wave_stack(tide_m, surge_m, phase_deg)
    WAVE_BENCH["tries"] += 1
    WAVE_BENCH["best"] = peak if WAVE_BENCH["best"] is None else max(WAVE_BENCH["best"], peak)
    if phase_deg <= 10:
        kind, verdict = "in step", "In step, the two waves simply add: the worst case for flooding."
    elif phase_deg >= 170:
        kind, verdict = "opposite", "Nearly opposite, the waves cancel and the peak is small."
    else:
        kind, verdict = "partly in step", "Partly in step: part of each wave adds and part cancels."
    keep_add("waves", kind)
    return (f"A {tide_m:g} m tide plus a {surge_m:g} m surge, {phase_deg:g} degrees apart, peaks at {peak:.2f} m. {verdict} "
            f"Settings tried: {WAVE_BENCH['tries']}. Highest peak found: {WAVE_BENCH['best']:.2f} m.")


def wave_curve(tide_m, surge_m, phase_deg):
    """One period of the tide (dashed), the surge (dotted) and their sum (solid), as an SVG."""
    def path(fn):
        return " ".join(f"{'M' if i == 0 else 'L'}{i * 5} {45 - fn(math.radians(i * 7.5)) * 7:.1f}" for i in range(49))
    phase = math.radians(phase_deg)
    return ('<svg viewBox="0 0 240 90" role="img" aria-label="The tide dashed, the surge dotted and their sum solid over one cycle">'
            f'<path d="{path(lambda t: tide_m * math.sin(t))}" fill="none" stroke="currentColor" stroke-dasharray="6 4"/>'
            f'<path d="{path(lambda t: surge_m * math.sin(t + phase))}" fill="none" stroke="currentColor" stroke-dasharray="1.5 3"/>'
            f'<path d="{path(lambda t: tide_m * math.sin(t) + surge_m * math.sin(t + phase))}" fill="none" stroke="#2fa8d8" stroke-width="2.5"/></svg>')


def _slider(ident, label, low, high, step, value):
    return (f'<label for="{ident}">{label}</label><input type="range" id="{ident}" min="{low}" max="{high}" step="{step}" '
            f'value="{value}" data-change="bench:{ident[10:]}">')


_values = {"tide": 1.0, "surge": 1.0, "phase": 0.0}
_shown = {"text": "Move a slider to stack the two waves."}


def bench_body(state):
    v = _values
    return (_slider("wavebench-tide", "Tide (m)", 0, 3, 0.25, f"{v['tide']:g}") + _slider("wavebench-surge", "Surge (m)", 0, 3, 0.25, f"{v['surge']:g}")
            + _slider("wavebench-phase", "Apart by (degrees)", 0, 180, 15, f"{v['phase']:g}")
            + wave_curve(v["tide"], v["surge"], v["phase"])
            + f'<p class="comparison-message" role="status">{_shown["text"]}</p>'
            + note(f"Patterns seen: {len(keep_ids('waves'))} of {len(_KINDS)}."))


def bench_act(state, name, arg):
    if name not in _values:
        return ""
    try:
        value = float(arg)
    except ValueError:
        return ""
    _values[name] = max(0.0, min(180.0 if name == "phase" else 3.0, value))
    _shown["text"] = wave_bench_text(_values["tide"], _values["surge"], _values["phase"])
    return _shown["text"]


section("bench", "puzzles", "Wave bench", "Stack a tide wave and a surge wave. When they arrive together, they add up.", bench_body, bench_act)
