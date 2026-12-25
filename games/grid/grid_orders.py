"""R4-PG-2 work orders: three open jobs at all times, done in any order; each one finished puts a keepsake on the
control room desk. Kept in the record book across runs."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set
from grid_deck import notice, panel, para
from grid_rules import RENEWABLE_TYPES

OPEN_JOBS = 3


def _clean_percent(state):
    return round((1 - state.fossil_share()) * 100) if state.total_capacity() >= 50 else 0


def _built(plant):
    return lambda state: state.cumulative_built[plant]


# (id, job, need, have(state), keepsake)
JOBS = (
    ("clean40", "Reach 40% clean capacity (with 50 capacity or more)", 40, _clean_percent, "\U0001F331 A potted seedling"),
    ("battery2", "Build 2 batteries", 2, _built("battery"), "\U0001F50B A spare cell paperweight"),
    ("streak3", "Go 3 rounds with no brownout or damage", 3, lambda s: s.best_clean_streak, "☕ A quiet-shift mug"),
    ("round10", "Reach round 10", 10, lambda s: s.round_number, "\U0001F4C5 A tear-off calendar"),
    ("wind5", "Build 5 wind plants", 5, _built("wind"), "\U0001F3D0 A paper windmill"),
    ("cover", "From round 5, have capacity at least equal to demand", 1,
     lambda s: int(s.round_number >= 5 and s.total_capacity() >= s.demand), "\U0001F4DE A red telephone"),
    ("solar10", "Build 10 solar plants", 10, _built("solar"), "\U0001F576️ A pair of sunglasses"),
    ("care3", "Carry out maintenance 3 times", 3, lambda s: s.maintenance_actions_count, "\U0001F527 A worn spanner"),
    ("funds1000", "Hold 1000 funds at once", 1000, lambda s: int(s.funds), "\U0001F416 A desk piggy bank"),
    ("clean80", "Reach 80% clean capacity", 80, _clean_percent, "\U0001F333 A framed tree print"),
    ("hydro2", "Build 2 hydro plants", 2, _built("hydro"), "\U0001F41F A small fish tank"),
    ("streak8", "Go 8 rounds with no brownout or damage", 8, lambda s: s.best_clean_streak, "\U0001F9F6 A half-knitted scarf"),
    ("saver2", "Invest in demand response twice", 2, lambda s: s.demand_response_level, "\U0001F4A1 A very old light bulb"),
    ("nofossil", "Run 150 capacity or more with no fossil plants", 150,
     lambda s: int(s.total_capacity()) if s.fossil_share() == 0 else 0, "\U0001F99C A cheerful parrot"),
    ("perfect5", "Make 5 perfect rounds in a row", 5, lambda s: s.best_perfect_streak, "\U0001F3C6 A small brass cup"),
    ("cap300", "Reach 300 capacity", 300, lambda s: int(s.total_capacity()), "\U0001F5FA️ A wall map of the valley"),
    ("round25", "Reach round 25", 25, lambda s: s.round_number, "\U0001F570️ A retirement clock"),
    ("green3", "Build a solar, a wind and a hydro plant in one run", 3,
     lambda s: sum(1 for t in RENEWABLE_TYPES if s.cumulative_built[t]), "\U0001F308 A rainbow sticker"),
)


def job_done(job_id):
    return book_get(f"order:{job_id}") > 0


def open_jobs():
    return [job for job in JOBS if not job_done(job[0])][:OPEN_JOBS]


def check_orders():
    """Finish every open job that is met (a newly opened one may be met already)."""
    finished = []
    while True:
        met = [job for job in open_jobs() if job[3](runstate.state) >= job[2]]
        if not met or not all(book_set(f"order:{job[0]}", 1) for job in met):
            return finished
        finished.extend(met)


_fresh = []


@on_after_action
def record_orders():
    finished = check_orders()
    if finished:
        earlier = _fresh[1] if _fresh and _fresh[0] == runstate.state.round_number else []
        _fresh[:] = [runstate.state.round_number, earlier + finished]


@notice
def orders_notice():
    if _fresh and _fresh[0] == runstate.state.round_number:
        return para("Work order done! On your desk: " + ", ".join(job[4] for job in _fresh[1]) + ".", "callout")
    return ""


def shelf():
    return [job for job in JOBS if job_done(job[0])]


def orders_body():
    out = para("Three jobs are always open. Do them in any order; each puts a keepsake on your desk.")
    for job_id, text, need, have, keepsake in open_jobs():
        now = min(need, have(runstate.state))
        out += (f'<div class="deck-row">{text} ({now} of {need})<br><progress max="{need}" value="{now}" '
                f'aria-label="{text}"></progress></div>')
    if not open_jobs():
        out += para("Every work order is done.")
    out += f"<h4>Desk shelf: {len(shelf())} of {len(JOBS)}</h4>"
    if shelf():
        out += "<ul>" + "".join(f"<li>{job[4]} ({job[1]})</li>" for job in shelf()) + "</ul>"
    return out


panel("orders-panel", "deck-goals", "Work orders", orders_body,
      summary=lambda: f"Work orders (desk shelf {len(shelf())} of {len(JOBS)})")
