"""Style fit: how well a session suited the resident's playstyle, computed in code (never by the model).

Two numbers, both 0..1, both weighted by the style's six weights (styles.py), so a style only cares about the
dimensions it has weight on:

  outlet      what the MODE offers the style:  sum(weight * affordance) / sum(weight)   (affordances.py, authored)
  expression  what the SESSION did with it:    sum(weight * measured) / sum(weight)     (the adapter's signals)
  fit         both together:                   sum(weight * affordance * measured) / sum(weight)

``measured`` per dimension, from the adapter's plain signals (all clamped 0..1):
  efficiency       won under par 1.0; at par 0.85; each ping over par -0.15 (floor 0.1); lost 0.1 * fraction solved;
                   given up or ended on a cap 0
  completion       fraction of the transmitters correctly marked (0 if it never finished)
  risk             committed an answer with pings to spare: 1 - pings_used / budget (0 if it gave up)
  novelty          1.0 if the mode was new to it (not in its recent modes), else 0.2
  exploit_seeking  odd edge-testing: (outer-ring pings + rejected picks) / 2, at most 1
  randomness       scattershot: (repeated moves + zero readings beyond the first) / 3, at most 1

Verdicts: ``no_outlet`` when outlet < NO_OUTLET (the mode cannot give this style much at all); else ``flow`` when
fit >= FLOW_FIT; else ``middling``. Effects (apply_fit): flow raises attachment and curiosity; no outlet raises boredom
and, in pick_mode, steers it to a different mode; middling nudges boredom a little. A poor fit is never guilt toward
the owner: it is only ever a mood and, later, a complaint or wish about the game.
"""

import random

from resident.affordances import get_affordance
from resident.state import MOOD_KEYS, clamp01
from resident.styles import STYLE_KEYS

FLOW_FIT = 0.45
NO_OUTLET = 0.30
FIT_EMA = 0.5   # how fast the remembered fit per mode follows the newest session


def _weighted(weights, values):
    total = sum(weights[k] for k in STYLE_KEYS)
    if total <= 0:
        return 0.0
    return sum(weights[k] * values[k] for k in STYLE_KEYS) / total


def outlet(weights, affordance):
    """What a mode offers a style (0..1). None (no table entry) offers nothing."""
    if affordance is None:
        return 0.0
    return _weighted(weights, affordance)


def measured(signals, new_mode=False):
    """The six measured numbers (0..1 each) for one session."""
    finished = bool(signals.get("finished"))
    won = bool(signals.get("won"))
    ended_early = bool(signals.get("gave_up") or signals.get("capped"))
    fraction = float(signals.get("fraction_solved", 0.0))
    vs_par = int(signals.get("pings_vs_par", 0))
    if not finished or ended_early:
        efficiency = 0.0
    elif won:
        efficiency = 1.0 if vs_par < 0 else max(0.1, 0.85 - 0.15 * vs_par)
    else:
        efficiency = 0.1 * fraction
    budget = max(1, int(signals.get("budget", 1)))
    risk = 0.0 if (not finished or ended_early) else clamp01(1.0 - float(signals.get("pings_used", 0)) / budget)
    odd_edges = int(signals.get("boundary_moves", 0)) + int(signals.get("moves_rejected", 0))
    scatter = int(signals.get("repeated_moves", 0)) + max(0, int(signals.get("zero_readings", 0)) - 1)
    return {
        "efficiency": clamp01(efficiency),
        "completion": clamp01(fraction) if finished else 0.0,
        "risk": risk,
        "novelty": 1.0 if new_mode else 0.2,
        "exploit_seeking": clamp01(odd_edges / 2.0),
        "randomness": clamp01(scatter / 3.0),
    }


def session_fit(weights, game, signals, new_mode=False):
    """The fit of one session: a dict with outlet, expression, fit, verdict and the measured numbers."""
    affordance = get_affordance(game, signals.get("mode"))
    mes = measured(signals, new_mode)
    out = outlet(weights, affordance)
    if affordance is None:
        fit = 0.0
    else:
        fit = _weighted(weights, dict((k, affordance[k] * mes[k]) for k in STYLE_KEYS))
    verdict = "no_outlet" if out < NO_OUTLET else ("flow" if fit >= FLOW_FIT else "middling")
    return {
        "game": game, "mode": signals.get("mode"), "outlet": round(out, 4), "expression": round(_weighted(weights, mes), 4),
        "fit": round(fit, 4), "verdict": verdict, "measured": dict((k, round(v, 4)) for k, v in mes.items()),
    }


def apply_fit(moods, result):
    """New moods (the input is not changed) after a session of the given fit result.
      flow       attachment +0.12 * fit, curiosity +0.06 * fit
      no_outlet  boredom +0.12
      middling   boredom +0.02"""
    new = dict(moods)
    if result["verdict"] == "flow":
        new["attachment"] += 0.12 * result["fit"]
        new["curiosity"] += 0.06 * result["fit"]
    elif result["verdict"] == "no_outlet":
        new["boredom"] += 0.12
    else:
        new["boredom"] += 0.02
    return dict((k, round(clamp01(new[k]), 4)) for k in MOOD_KEYS)


def record_fit(state, mode, fit):
    """Remember how well this mode has suited it: an exponential average per mode, kept in the state's history."""
    old = state["history"]["mode_fit"].get(mode)
    value = fit if old is None else (1 - FIT_EMA) * old + FIT_EMA * fit
    state["history"]["mode_fit"][mode] = round(clamp01(value), 4)


def score_modes(state, weights, game, modes):
    """A score for each mode, from the style, the moods and what it remembers working (higher is better):
      + outlet of the mode for the style
      + 0.5 * the remembered fit of the mode (its own outlet if never played)
      + boredom * 0.6 if it differs from last time, - boredom * 0.6 if it is the same mode again
      + curiosity * 0.5 * the mode's novelty affordance (x0.3 if played recently)
      + attachment * 0.5 * the remembered fit (the mode that has worked pulls it back)
      - 0.5 if the mode has no real outlet for the style"""
    hist = state["history"]
    moods = state["moods"]
    scores = {}
    for mode in modes:
        aff = get_affordance(game, mode)
        out = outlet(weights, aff)
        remembered = hist["mode_fit"].get(mode)
        base = remembered if remembered is not None else out
        score = out + 0.5 * base
        score += moods["boredom"] * (-0.6 if hist["last_mode"] == mode else 0.6)
        novelty = aff["novelty"] if aff else 0.0
        score += moods["curiosity"] * 0.5 * novelty * (0.3 if mode in hist["recent_modes"] else 1.0)
        score += moods["attachment"] * 0.5 * (remembered if remembered is not None else 0.0)
        if out < NO_OUTLET:
            score -= 0.5
        scores[mode] = round(score, 6)
    return scores


def pick_mode(state, weights, game, modes, seed=0, exclude=()):
    """(mode, scores): the best-scoring mode that is not excluded (a daily already played today, say). Ties are broken by
    a seeded shuffle, so the same state and seed always give the same answer. If everything is excluded, all are allowed."""
    allowed = [m for m in modes if m not in set(exclude)] or list(modes)
    rng = random.Random(int(seed))
    tiebreak = dict((m, rng.random()) for m in sorted(allowed))
    scores = score_modes(state, weights, game, allowed)
    best = max(allowed, key=lambda m: (scores[m], tiebreak[m]))
    return best, scores
