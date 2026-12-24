"""L-27: the highlight reel on the arcade games' result screens: best combo, quickest right answer and the toughest word
beaten. It lives on the minigame side; Review and the proficiency tests have their own reel in champ_leech.py (there
the page times the answers, only for the results screen). Session state only, never saved, and it changes no score and no plot.
Part of the split of the old single-file minigames.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

_runs = {}       # mode -> {"combo", "best", "quickest", "mark", "toughest", "toughest_misses"}
_misses = {}     # word -> times missed this sitting and not yet answered right
_current = {"mode": None}


def now_ms():
    """The page's own clock in milliseconds, or None where there is no page."""
    try:
        from js import Date  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
        return float(Date.now())
    except Exception:
        return None


def start_run(mode):
    _runs[mode] = {"combo": 0, "best": 0, "quickest": None, "mark": now_ms(), "toughest": None, "toughest_misses": 0}
    _current["mode"] = mode


def note_answer(mode, correct):
    """One answered question: keeps the run of right answers and the quickest right one (the time since the run began
    or since the previous answer)."""
    run = _runs.get(mode)
    _current["mode"] = mode
    if run is None:
        return
    now = now_ms()
    if correct:
        run["combo"] += 1
        run["best"] = max(run["best"], run["combo"])
        if now is not None and run["mark"] is not None and now > run["mark"]:
            took = now - run["mark"]
            if run["quickest"] is None or took < run["quickest"]:
                run["quickest"] = took
    else:
        run["combo"] = 0
    run["mark"] = now


def note_word(word, correct):
    """Which word the last answer was about: one missed earlier and now answered right is a 'toughest word' candidate."""
    run = _runs.get(_current["mode"])
    if not word or run is None:
        return
    if not correct:
        _misses[word] = _misses.get(word, 0) + 1
        return
    before = _misses.pop(word, 0)
    if before > run["toughest_misses"]:
        run["toughest"], run["toughest_misses"] = word, before


def reel_text(mode):
    run = _runs.get(mode)
    if run is None:
        return ""
    parts = []
    if run["best"] >= 2:
        parts.append(f"best combo {run['best']} in a row")
    if run["quickest"] is not None:
        parts.append(f"quickest right answer {run['quickest'] / 1000:.1f} s")
    if run["toughest"]:
        times = run["toughest_misses"]
        parts.append(f"toughest word beaten: {run['toughest']} (missed {times} time{'s' if times != 1 else ''} before)")
    return "Highlights: " + "; ".join(parts) + "." if parts else ""
