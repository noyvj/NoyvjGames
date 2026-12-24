"""What the Desktop and phone ring tools read and do (ring drag, saved splits, sheet, history, split view).

The JavaScript calls these through window.pyodide.globals.get(name). Every purchase goes through the ordinary buying
rules (ChainState.invest_many inside _run_action); a plan is only a preview until a button confirms it."""

import json

import loop_runstate as runstate
from loop_career import career_best
from loop_bridge import _confirm_dialog_ask, _haptic, _setting_number
from loop_achievements import _seed_achievement_toast_baseline
from loop_handlers import _run_action, on_advance_cycle
from loop_history import history_go, history_list
from loop_renderer import render
from loop_planner import _clone_chain
from loop_visual_maps import supply_map_visual_html
from loop_rules import (
    BUY_KINDS, BUY_LABELS, CATEGORY_LOOP_DETAIL, CIRCULARITY_INVESTMENTS, EXTRACTION_COST_PER_UNIT, GOODS_CATEGORIES,
)

MAX_STEP = 100  # no plan asks for more than this of one kind


def _clean_counts(value):
    """{kind: count} from a dict or JSON text: known kinds only, whole counts from 1 to MAX_STEP."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    if not isinstance(value, dict):
        return {}
    out = {}
    for kind in BUY_KINDS:
        number = value.get(kind, 0)
        if isinstance(number, (int, float)) and not isinstance(number, bool) and number >= 1:
            out[kind] = min(MAX_STEP, int(number))
    return out


def _numbers(chain):
    extraction = chain.new_extraction_needed()
    return {
        "funds": chain.funds,
        "fraction": chain.circular_fraction_this_cycle(),
        "extraction": extraction,
        "bill": extraction * EXTRACTION_COST_PER_UNIT * chain.price_multiplier(),
        "supply": {m: chain.measure_supply(m) for m in CIRCULARITY_INVESTMENTS},
    }


def ring_state():
    """The chain as the ring tools see it (JSON)."""
    chain = runstate.chain
    measures = {}
    for key, spec in CIRCULARITY_INVESTMENTS.items():
        measures[key] = {
            "label": spec["label"], "icon": spec["icon"], "count": chain.circularity_investment[key],
            "cost": chain.unit_cost(key), "supply": chain.measure_supply(key), "allowed": chain.allows(key),
            "focus": chain.waste_focus == key, "redesign": chain.redesign_level[key],
        }
    last = chain.ledger[-1] if chain.ledger else None
    data = _numbers(chain)
    data.update({
        "cycle": chain.cycle_number, "need": chain.material_need(), "target": chain.target,
        "imported": chain.imported_supply(), "surplus": chain.exportable_surplus(),
        "decided": chain.puzzle_outcome() or "", "measures": measures, "goods": chain.goods_category,
        "started": chain.total_produced > 0,
        "costs": {kind: chain.unit_cost(kind) for kind in BUY_KINDS},
        "labels": dict(BUY_LABELS), "buys_now": dict(zip(BUY_KINDS, chain.buys_now)),
        "last_split": last_split(),
        "last": None if last is None else {
            k: last[k] for k in ("cycle", "repair", "reuse", "recycle", "trade", "extraction")
        },
        "last_fraction": chain.circular_fraction_log[-1] if chain.circular_fraction_log else None,
    })
    return json.dumps(data)


def preview_split(counts_json):
    """What buying `counts_json` would leave: run on a copy, the chain itself is not touched (JSON)."""
    wanted = _clean_counts(counts_json)
    twin = _clone_chain()
    bought, short = {}, {}
    funds = twin.funds
    for kind, count in wanted.items():
        got = twin.invest_many(kind, count)
        if got:
            bought[kind] = got
        if got < count:
            short[kind] = count - got
    data = _numbers(twin)
    data.update({"bought": bought, "short": short, "cost": funds - twin.funds, "before": _numbers(runstate.chain)})
    return json.dumps(data)


def last_split():
    """{kind: count} bought in the most recent cycle that bought anything, else {}."""
    for row in reversed(runstate.chain.buy_log):
        counts = {kind: n for kind, n in zip(BUY_KINDS, row) if n}
        if counts:
            return counts
    return {}


def split_cost(counts):
    return sum(runstate.chain.unit_cost(kind) * n for kind, n in counts.items())


def apply_split(counts_json, then=None):
    """Buys a split for real. Returns "nothing", "asked" (the spend confirmation from Settings is up) or "bought".
    `then` runs after the purchase."""
    counts = _clean_counts(counts_json)
    chain = runstate.chain
    counts = {kind: n for kind, n in counts.items() if chain.affordable_count(kind, 1)}
    if not counts or chain.puzzle_outcome():
        return "nothing"
    total = min(split_cost(counts), chain.funds)

    def _do():
        def _buy():
            for kind, n in counts.items():
                runstate.chain.invest_many(kind, n)

        _run_action(_buy)
        _haptic(20)
        if then is not None:
            then()

    percent = _setting_number("confirmThreshold", 0)
    if percent > 0 and chain.funds > 0 and total > chain.funds * percent / 100.0:
        _confirm_dialog_ask(
            action_id="loop-spend",
            message=f"Spend up to {total:.0f} of {chain.funds:.0f} funds on {split_text(counts)}?",
            confirm_label="Spend",
            on_confirm=_do,
        )
        return "asked"
    _do()
    return "bought"


def repeat_and_advance():
    """One press for a tired player: buys the last split (unless something was already bought this cycle), then runs
    the cycle. Returns apply_split()'s answer, "nothing" when it only advanced, or "finished" for a decided level."""
    chain = runstate.chain
    if chain.puzzle_outcome():
        return "finished"
    counts = {} if any(chain.buys_now) else last_split()
    result = apply_split(counts, then=lambda: on_advance_cycle())
    if result == "nothing":
        on_advance_cycle()
    return result


def split_text(counts):
    return ", ".join(f"{BUY_LABELS[kind]} x{counts[kind]}" for kind in BUY_KINDS if counts.get(kind)) or "nothing"


def goods_chain(category):
    """One goods category's chain in plain words (JSON), or "null" for an unknown one."""
    spec = GOODS_CATEGORIES.get(category)
    if spec is None:
        return "null"
    item = spec["vignette_item"]
    return json.dumps({
        "title": f"The {spec['label']} chain",
        "lines": [
            f"Extract: raw material is mined for {item}.",
            f"Manufacture: the material becomes {item}.",
            f"Use: {item} is used.",
            f"Discard: in a straight line it is then thrown away.",
            f"Closed loop: {item} again, but {CATEGORY_LOOP_DETAIL[category]['closed'][0]}.",
        ],
    })


def goods_compare(category):
    """The chain now against the last finished cycle, with this category's best records (JSON)."""
    spec = GOODS_CATEGORIES.get(category)
    if spec is None:
        return "null"
    chain = runstate.chain
    rows = []
    if chain.ledger:
        last = chain.ledger[-1]
        rows = [
            ["Circular share", f"{chain.circular_fraction_log[-1] * 100:.0f}%", f"{chain.circular_fraction_this_cycle() * 100:.0f}%"],
            ["New material", f"{last['extraction']:.0f}", f"{chain.new_extraction_needed():.0f}"],
            ["Imported", f"{last['trade']:.0f}", f"{chain.imported_supply():.0f}"],
            ["Funds", f"{last['funds_after']:.0f}", f"{chain.funds:.0f}"],
        ]
    best = career_best.get(category, {})
    notes = []
    if "best_score" in best:
        notes.append(f"best score {best['best_score']:.0f}")
    if "fastest_close" in best:
        notes.append(f"fastest close cycle {best['fastest_close']:.0f}")
    if "best_streak" in best:
        notes.append(f"best closed streak {best['best_streak']:.0f}")
    return json.dumps({
        "title": f"{spec['label'].capitalize()}: now against last cycle",
        "current": category == chain.goods_category,
        "rows": rows,
        "best": ", ".join(notes) if notes else "no record yet",
    })


def split_view_data():
    """The split view (JSON): the chain drawing and the materials of each cycle, newest last."""
    chain = runstate.chain
    keys = ("cycle", "extraction", "repair", "reuse", "recycle", "trade")
    return json.dumps({
        "svg": supply_map_visual_html(),
        "rows": [{k: row[k] for k in keys} for row in chain.ledger[-40:]],
        "now": {
            "cycle": chain.cycle_number, "extraction": chain.new_extraction_needed(), "repair": chain.measure_supply("repair"),
            "reuse": chain.measure_supply("reuse"), "recycle": chain.measure_supply("recycle"), "trade": chain.imported_supply(),
        },
    })


def history_state():
    """The purchases of this cycle: {labels, done} (JSON)."""
    return json.dumps(history_list())


def history_jump(count):
    """Keeps the first `count` purchases of this cycle and takes back the rest (or puts them back)."""
    if runstate.watch_active or not history_go(count):
        return False
    _seed_achievement_toast_baseline()
    render()
    return True


def history_undo():
    return history_jump(history_list()["done"] - 1)


def history_redo():
    return history_jump(history_list()["done"] + 1)


def flows_text(measure):
    """What flows into and out of one ring node, in plain words (JSON), or "null"."""
    spec = CIRCULARITY_INVESTMENTS.get(measure)
    if spec is None:
        return "null"
    chain = runstate.chain
    supply, need = chain.measure_supply(measure), chain.material_need()
    into = {
        "repair": "worn or broken goods that people still want to use",
        "reuse": "used goods handed back after their first life",
        "recycle": "discarded goods, taken apart for their materials",
    }[measure]
    return json.dumps({
        "title": spec["label"],
        "lines": [
            f"In: {into}.",
            f"Out: {supply:.0f} units a cycle back to Manufacture, of the {need:.0f} the chain needs."
            if supply > 0 else f"Out: nothing yet. Each one bought sends back {chain.supply_per_unit(measure):g} units a cycle.",
            f"You own {chain.circularity_investment[measure]}. One more costs {chain.unit_cost(measure)}.",
            f"Every unit it sends back is one less unit of new material: {chain.new_extraction_needed():.0f} are still new.",
        ],
    })
