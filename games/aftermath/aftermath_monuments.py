"""GE-30: named legacy monuments. A run that lands in your top three scores adds a small monument to the settlement art
(with a plaque naming the settlement) and a line on the trophy shelf at the foot of Past Runs. Monuments are kept for good."""

from js import document

import aftermath_runstate as runstate
from aftermath_persist import _el, save_meta

MONUMENT_MIN_RUNS = 4  # finished runs needed before a top-three finish means something (a first run is always "top 3")
MONUMENT_MAX_KEPT = 30
MONUMENT_MAX_SHOWN = 6  # the art stays small: the newest few are drawn, the shelf lists every one
MONUMENT_ICONS = {1: "\U0001F5FF", 2: "\U0001F5FC", 3: "⛲"}  # moai, tower, fountain
RANK_WORDS = {1: "your best run", 2: "your second best run", 3: "your third best run"}


def score_rank(score, earlier_scores):
    """1 for a score no earlier run reached, 2 when one did, and so on (ties share the better place)."""
    return 1 + sum(1 for other in earlier_scores if other > score)


def monuments():
    """The kept monuments, oldest first."""
    return runstate.meta.get("monuments", [])


def earn_monument(run):
    """Called once when a run pays out (after its score joined run_history). Adds a monument when the run is in the top
    three of at least MONUMENT_MIN_RUNS, was not helped by neighbour aid and was not a hand-built schedule (the same runs
    that never count as records). Returns the monument or None."""
    history = runstate.run_history
    if len(history) < MONUMENT_MIN_RUNS or run.custom_events or run.aid_given or run.off_records:  # GE-4 / GE-8: a boss or districts run is kept off records
        return None
    rank = score_rank(run.run_score(), history[:-1])
    if rank > 3:
        return None
    name = runstate.meta.get("settlement_name") or "Unnamed settlement"
    monument = {"run": int(run.run_number), "score": int(round(run.run_score())), "rank": rank, "name": name}
    kept = (monuments() + [monument])[-MONUMENT_MAX_KEPT:]
    runstate.meta["monuments"] = kept
    save_meta()
    return monument


def plaque_text(monument):
    return f"“{monument['name']}”: run {monument['run']}, score {monument['score']}, {RANK_WORDS[monument['rank']]} at the time"


def build_trophy_shelf():
    """Adds the shelf's container to the foot of the Past Runs panel (once; the page holds no markup for it)."""
    panel = _el("past-runs-panel")
    if panel is None or _el("trophy-shelf") is not None:
        return
    shelf = document.createElement("div")
    shelf.id = "trophy-shelf"
    shelf.className = "trophy-shelf"
    shelf.hidden = True
    panel.appendChild(shelf)


def render_monuments():
    """Draws the newest monuments in the settlement art (decorative) and lists every one on the trophy shelf."""
    found = monuments()
    art = _el("settlement-visual")
    if art is not None:
        row = _el("settlement-monuments")
        if row is None:
            row = document.createElement("div")
            row.id = "settlement-monuments"
            row.className = "settlement-monuments"
            row.setAttribute("aria-hidden", "true")
            art.appendChild(row)
        row.innerHTML = ""
        for monument in found[-MONUMENT_MAX_SHOWN:]:
            icon = document.createElement("span")
            icon.className = f"settlement-monument settlement-monument--rank-{monument['rank']}"
            icon.innerText = MONUMENT_ICONS[monument["rank"]]
            icon.title = plaque_text(monument)
            row.appendChild(icon)
    shelf = _el("trophy-shelf")
    if shelf is not None:
        shelf.innerHTML = ""
        shelf.hidden = not found
        if found:
            heading = document.createElement("p")
            heading.className = "trophy-shelf-heading"
            heading.innerText = f"Trophy shelf ({len(found)} monument{'s' if len(found) != 1 else ''}, kept for good)"
            shelf.appendChild(heading)
            for monument in reversed(found):
                line = document.createElement("p")
                line.className = "trophy-shelf-line"
                line.innerText = f"{MONUMENT_ICONS[monument['rank']]} {plaque_text(monument)}"
                shelf.appendChild(line)
