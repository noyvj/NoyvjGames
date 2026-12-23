"""GH-6 Chain Puzzle Mode: hand-authored levels played on a chain of their own while the player's chain is set aside
(runstate.parked_chain), picked on the shared level select (shared/level-select.js through loop-levels.js).
Every `par` is a cycle count a solver reached (tests/test_puzzles.py plays it again)."""

import json

from js import document
from pyodide.ffi import create_proxy

import loop_daily
import loop_runstate as runstate
from loop_career import career_puzzles
from loop_model import ChainState
from loop_planner import plan_clear
from loop_rules import BOTTLENECK_CAP, BUY_KINDS, CIRCULARITY_INVESTMENTS, PUZZLES, WIDEN_COST, WIDEN_MAX, WIDEN_UNITS

PUZZLE_BY_ID = {level["id"]: level for level in PUZZLES}
KIND_NAMES = {"trade": "Trade Link", "regional": "Regional Partner", "overseas": "Overseas Consortium"}
KIND_NAMES.update({m: spec["label"] for m, spec in CIRCULARITY_INVESTMENTS.items()})
BUY_BUTTONS = {
    "repair": "repair-invest-button", "reuse": "reuse-invest-button", "recycle": "recycle-invest-button",
    "trade": "trade-link-invest-button", "regional": "regional-trade-invest-button",
    "overseas": "overseas-trade-invest-button",
}
# Buttons nothing else re-enables: they are unlocked at the start of a render and locked again at its end.
PUZZLE_LOCKS = (
    "reset-chain-button", "advance-cycle-button", "culture-invest-button", "insurance-button", "market-shocks-button",
    "rival-button", "pool-donate-button",
) + tuple(f"{what}-{m}-button" for what in ("focus", "redesign") for m in CIRCULARITY_INVESTMENTS)
_locked = []


def requires_count(index):
    """The first three are open; each later one needs one more level finished."""
    return max(0, index - 2)


def puzzle_unlocked(level_id):
    ids = [level["id"] for level in PUZZLES]
    if level_id not in ids:
        return False
    if PUZZLE_BY_ID[level_id]["open_now"]:
        return True
    return len([i for i in career_puzzles if i != level_id]) >= requires_count(ids.index(level_id))


def stars_for(level, cycles):
    if cycles <= level["par"]:
        return 3
    return 2 if cycles <= level["par"] + 1 else 1


def stars_text(stars):
    return "\u2605" * stars + "\u2606" * (3 - stars)


def enter_puzzle(level_id):
    """Sets the chain in play aside (once) and starts the level on a fresh chain. False for an unknown or locked one."""
    if not puzzle_unlocked(level_id):
        return False
    level = PUZZLE_BY_ID[level_id]
    if runstate.parked_chain is None:
        runstate.parked_chain = runstate.chain
    chain = ChainState()
    chain.puzzle = level
    chain.funds = float(level["funds"])
    chain.target = float(level["target"])
    chain.tier = level["tier"]
    runstate.chain = chain
    plan_clear()
    return True


def leave_puzzle():
    """Brings the set-aside chain back. False when no puzzle is being played."""
    if runstate.parked_chain is None:
        return False
    runstate.chain, runstate.parked_chain = runstate.parked_chain, None
    plan_clear()
    return True


def note_puzzle_result():
    """After a cycle: a won level keeps its most stars and fewest cycles. Returns the stars just earned, else 0."""
    chain = runstate.chain
    if chain.puzzle is None or chain.puzzle_outcome() != "won":
        return 0
    cycles = len(chain.circular_fraction_log)
    stars = stars_for(chain.puzzle, cycles)
    old = career_puzzles.get(chain.puzzle["id"])
    if old is None or cycles < old["cycles"]:
        career_puzzles[chain.puzzle["id"]] = {"stars": max(stars, old["stars"] if old else 0), "cycles": cycles}
    return stars


def goal_text(level):
    text = f"Reach {level['goal'] * 100:.0f}% circular in one cycle within {level['limit']} cycles (3 stars by cycle {level['par']})."
    if level["max_extracted"] is not None:
        text += f" Extract no more than {level['max_extracted']:.0f} units in all."
    if level["bottleneck"]:
        text += (
            f" Bottleneck: each of Repair, Reuse and Recycling passes only {BOTTLENECK_CAP:.0f} units a cycle; widening one "
            f"costs {WIDEN_COST} and adds {WIDEN_UNITS:.0f} (up to {WIDEN_MAX} times)."
        )
    if len(level["allowed"]) < len(BUY_KINDS):
        text += " You can only buy: " + ", ".join(KIND_NAMES[k] for k in level["allowed"]) + "."
    return text


def progress_text():
    chain = runstate.chain
    level = chain.puzzle
    used = len(chain.circular_fraction_log)
    outcome = chain.puzzle_outcome()
    budget = level["max_extracted"]
    spent = "" if budget is None else f" Extracted {chain.total_extracted:.0f} of {budget:.0f}."
    if outcome == "won":
        return f"Solved in {used} cycle{'' if used == 1 else 's'}: {stars_text(stars_for(level, used))}.{spent}"
    if outcome == "failed":
        over = budget is not None and chain.total_extracted > budget
        return ("Over the extraction limit." if over else "Out of cycles.") + spent + " Retry to try another way."
    return f"Cycle {used + 1} of {level['limit']}.{spent}"


def levels_view():
    """What the level select needs: the level cards and the player's progress."""
    levels = [{
        "id": level["id"], "title": level["title"], "kind": level["kind"], "blurb": goal_text(level),
        "requires_count": 0 if level["open_now"] else requires_count(i), "better": "higher",
    } for i, level in enumerate(PUZZLES)]
    done = [i for i in PUZZLE_BY_ID if i in career_puzzles]
    best = {
        i: {"value": career_puzzles[i]["stars"],
            "text": f"{stars_text(career_puzzles[i]['stars'])} in {career_puzzles[i]['cycles']} cycle(s)"}
        for i in done
    }
    return {"levels": levels, "state": {"done": done, "best": best}}


def _element(tag, class_name, element_id, text=""):
    item = document.createElement(tag)
    item.className = class_name
    item.id = element_id
    if text:
        item.innerText = text
    return item


def queue_text(overflow):
    """GH-8: one dot for every two units waiting behind a cap, twelve at most."""
    return "\u25cf" * min(12, int((overflow + 1) // 2))


def factory_line(measure):
    chain = runstate.chain
    text = f"{CIRCULARITY_INVESTMENTS[measure]['label']}: {chain.measure_supply(measure):.0f} of {chain.throughput_cap(measure):.0f} units pass"
    waiting = chain.measure_overflow(measure)
    return text + (f", {waiting:.0f} backed up." if waiting > 0 else ".")


def render_factory():
    """GH-8: the throughput rows, and the matching loop-ring nodes marked while something is backed up."""
    chain = runstate.chain
    active = chain.puzzle is not None and bool(chain.puzzle.get("bottleneck"))
    document.getElementById("puzzle-factory").hidden = not active
    for measure in CIRCULARITY_INVESTMENTS:
        node = document.getElementById(f"loop-ring-node-{measure}")
        if active and chain.measure_overflow(measure) > 0:
            node.classList.add("backed-up")
        else:
            node.classList.remove("backed-up")
        if not active:
            continue
        document.getElementById(f"factory-{measure}-text").innerText = factory_line(measure)
        document.getElementById(f"factory-{measure}-queue").innerText = queue_text(chain.measure_overflow(measure))
        button = document.getElementById(f"factory-{measure}-widen")
        full = chain.widen[measure] >= WIDEN_MAX
        button.innerText = "Widest" if full else f"Widen (+{WIDEN_UNITS:.0f}, {WIDEN_COST})"
        button.setAttribute("aria-label", f"Widen {CIRCULARITY_INVESTMENTS[measure]['label']}")
        button.disabled = not chain.can_widen(measure)


def build_puzzle_bar(on_retry, on_leave, on_widen):
    bar = document.getElementById("puzzle-bar")
    bar.innerHTML = ""
    bar.appendChild(_element("p", "comparison-message", "puzzle-goal"))
    progress = _element("p", "comparison-message", "puzzle-progress")
    progress.setAttribute("role", "status")
    bar.appendChild(progress)
    factory = _element("div", "factory-floor", "puzzle-factory")
    for measure in CIRCULARITY_INVESTMENTS:
        row = _element("div", "factory-row", f"factory-{measure}-row")
        row.appendChild(_element("span", "factory-text", f"factory-{measure}-text"))
        queue = _element("span", "factory-queue", f"factory-{measure}-queue")
        queue.setAttribute("aria-hidden", "true")
        row.appendChild(queue)
        widen = _element("button", "secondary goods-category-button", f"factory-{measure}-widen")
        widen.setAttribute("type", "button")
        widen.addEventListener("click", create_proxy(on_widen(measure)))
        row.appendChild(widen)
        factory.appendChild(row)
    bar.appendChild(factory)
    for element_id, text, handler in (("puzzle-retry-button", "Retry", on_retry), ("puzzle-leave-button", "Back to my chain", on_leave)):
        button = _element("button", "secondary goods-category-button", element_id, text)
        button.setAttribute("type", "button")
        button.addEventListener("click", create_proxy(handler))
        bar.appendChild(button)


def unlock_puzzle_controls():
    while _locked:
        document.getElementById(_locked.pop()).disabled = False


def _lock(element_id):
    button = document.getElementById(element_id)
    if not button.disabled:
        button.disabled = True
        _locked.append(element_id)


def render_puzzle():
    """Last in render(): shows the puzzle bar and switches off what a puzzle does not offer."""
    chain = runstate.chain
    level = chain.puzzle
    bar = document.getElementById("puzzle-bar")
    bar.hidden = level is None
    _push_levels()
    render_factory()
    if level is None:
        return
    daily = bool(level.get("daily"))  # GH-7: the same bar, with the day's words
    document.getElementById("puzzle-goal").innerText = loop_daily.goal_text() if daily else (
        f"Puzzle: {level['title']}. {goal_text(level)} Your own chain is set aside; nothing you do here changes it."
    )
    document.getElementById("puzzle-progress").innerText = loop_daily.progress_text() if daily else progress_text()
    document.getElementById("goods-category-picker").hidden = True
    document.getElementById("relabel-goods-panel").hidden = True
    over = bool(chain.puzzle_outcome())
    for kind, element_id in BUY_BUTTONS.items():
        if over or not chain.allows(kind):
            _lock(element_id)
    for element_id in PUZZLE_LOCKS:
        if element_id != "advance-cycle-button" or over:
            _lock(element_id)


def _push_levels():
    try:
        from js import window  # noqa: PLC0415 -- the page only
        window.loopLevels(json.dumps(levels_view()))
    except (ImportError, AttributeError):
        pass
