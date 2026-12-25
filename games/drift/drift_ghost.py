"""Z-3e4: the ghost of your best region (shared/ghost.py): one wellbeing number per round, drawn dashed on the trend graph.

The region whose wellbeing score peaked highest on this device keeps its wellbeing log (one number per round, thinned to at
most 120 numbers by the shared recorder) in its own localStorage key. The NEXT page load draws it as a faint dashed line
behind the trend graph and says in words whether you are ahead of it; the line shown is the best run from before this
session started, so it never chases your own current line. Per browser, never in a save (saves load unchanged), and an
assisted run (I-3) neither becomes a ghost nor races one. "Show the ghost of my best region" (Settings area under the
graph) turns line and sentence off together; the choice lives in localStorage."""

import json

import ghost as ghost_lib
from js import document

import drift_runstate as runstate
from drift_civics import is_shaped
from drift_model_region import region
from drift_pages import _read_local_storage_item, _write_local_storage_item

GHOST_STORAGE_KEY = "drift-ghost-v1"
GHOST_PREF_KEY = "drift-ghost-on"
GHOST_MIN_ROUNDS = 4
GHOST_LABEL = "your best region"


def _ghost_el(element_id):
    try:
        return document.getElementById(element_id)
    except KeyError:
        return None


def _clean_record(raw):
    """A stored best region ({"result": score, "trace": shared trace}) or None if anything in it is unreadable."""
    if not isinstance(raw, dict):
        return None
    result = ghost_lib.clean_number(raw.get("result"))
    trace = ghost_lib.load(raw.get("trace"))
    if result is None or trace is None or not -1000 <= result <= 1000:
        return None
    return {"result": result, "trace": trace}


def load_ghost_record():
    raw = _read_local_storage_item(GHOST_STORAGE_KEY)
    if not raw:
        return None
    try:
        return _clean_record(json.loads(raw))
    except (ValueError, TypeError):
        return None


runstate.ghost_best = load_ghost_record()      # the stored record, raised during play
runstate.ghost_baseline = runstate.ghost_best  # what this session races (fixed at page load)


def ghost_eligible():
    return not runstate.assisted_run and not region.atlas_region and not is_shaped(region)


def ghost_enabled():
    return _read_local_storage_item(GHOST_PREF_KEY) != "0"


def maybe_update_ghost():
    """Called every render(): when this region's wellbeing is above the stored best, keep its path as the new best (the
    baseline on screen does not change until the next page load)."""
    log = region.wellbeing_log
    if not ghost_eligible() or len(log) < GHOST_MIN_ROUNDS:
        return False
    score = ghost_lib.clean_number(region.wellbeing_score())
    if score is None or score <= 0 or (runstate.ghost_best is not None and score <= runstate.ghost_best["result"]):
        return False
    recorder = ghost_lib.Recorder()
    for value in log:
        recorder.record(value)
    trace = recorder.trace("best region")
    if trace is None:
        return False
    runstate.ghost_best = {"result": score, "trace": trace}
    _write_local_storage_item(GHOST_STORAGE_KEY, json.dumps(runstate.ghost_best))
    return True


def ghost_values(rounds):
    """The ghost's wellbeing for rounds 1..rounds (as many as it has), for the trend graph's dashed line, or None."""
    if runstate.ghost_baseline is None or not ghost_eligible() or not ghost_enabled():
        return None
    trace = runstate.ghost_baseline["trace"]
    return [ghost_lib.value_at(trace, i) for i in range(1, min(int(rounds), trace["turns"]) + 1)]


def ghost_sentence():
    """The shared one-line sentence ('Ghost: you are 4 ahead of your best region at round 7.'), '' with no ghost or no rounds."""
    log = region.wellbeing_log
    if runstate.ghost_baseline is None or not ghost_eligible() or not log:
        return ""
    result = ghost_lib.compare(log, runstate.ghost_baseline["trace"])
    if result is not None and result["status"] in ("ahead", "behind"):
        lead = round(result["lead"])
        result = dict(result, status="level", lead=0) if lead == 0 else dict(result, lead=lead)
    text = ghost_lib.summary(result, label=GHOST_LABEL, unit=" wellbeing")
    return "Ghost: " + text[len("ghost: "):].replace(" turn ", " round ") + "."


def ghost_note_text():
    """The sentence under the trend graph: the shared comparison, or what the ghost is and how to get one."""
    if not ghost_eligible():
        return "Ghost: not used on an assisted run, because those never count toward a best."
    if runstate.ghost_baseline is None:
        return (f"Ghost: play {GHOST_MIN_ROUNDS} or more rounds and your best region is kept here to race next time, "
                "one wellbeing number per round.")
    return ghost_sentence() or (f"Ghost: your best region ran {runstate.ghost_baseline['trace']['turns']} rounds "
                                f"(wellbeing {runstate.ghost_baseline['result']:.0f}); it is compared with after every round.")


def render_ghost():
    note, wrap, toggle = _ghost_el("ghost-note"), _ghost_el("ghost-toggle-wrap"), _ghost_el("ghost-toggle")
    has_ghost = runstate.ghost_baseline is not None and ghost_eligible()
    if wrap is not None:
        wrap.hidden = not has_ghost
    if toggle is not None:
        toggle.checked = ghost_enabled()
    if note is not None:
        text = ghost_note_text() if has_ghost and ghost_enabled() else ""
        note.innerText = text
        note.hidden = not text
