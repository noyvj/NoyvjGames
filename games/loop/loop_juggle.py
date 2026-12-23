"""GH-27 Two-chain juggling: an optional mode in its own panel. Two goods categories share one funds pool and one damage
meter; investments spill by-products into the other chain and each trade partner supplies one side a cycle on a public
rotation (juggle_side in loop_rules.py). It never touches the chain in play, earns no achievements and enters no records.
State, rules, panel and save are all here; the numbers are JUGGLE_* in loop_rules.py."""

from js import document
from pyodide.ffi import create_proxy

import loop_runstate as runstate
from loop_bridge import _confirm_dialog_ask
from loop_rules import (
    CIRCULARITY_BONUS_WEIGHT, CIRCULARITY_INVESTMENTS, EXPORT_PRICE_PER_UNIT, EXTRACTION_COST_PER_UNIT, GOODS_CATEGORIES,
    IMPORT_SUPPLY_PER_UNIT, JUGGLE_DAMAGE_SCALE, JUGGLE_FUNDS, JUGGLE_MAX_BUYS, JUGGLE_SALE_PRICE, JUGGLE_SPILL,
    MAX_COST_MULTIPLIER, OVERSEAS_IMPORT_SUPPLY_PER_UNIT, PARTNER_COSTS, PARTNER_LABELS, PRODUCTION_TARGET,
    REGIONAL_IMPORT_SUPPLY_PER_UNIT, juggle_side,
)

MEASURES = tuple(CIRCULARITY_INVESTMENTS)
PARTNERS = ("trade", "regional", "overseas")
PARTNER_UNITS = {
    "trade": IMPORT_SUPPLY_PER_UNIT, "regional": REGIONAL_IMPORT_SUPPLY_PER_UNIT, "overseas": OVERSEAS_IMPORT_SUPPLY_PER_UNIT,
}
DEFAULT_PAIR = ("electronics", "clothing")


class JuggleState:
    def __init__(self, best=None):
        self.cycle = 1
        self.funds = JUGGLE_FUNDS
        self.extracted = 0.0
        self.cats = list(DEFAULT_PAIR)
        self.owned = [[0] * len(MEASURES), [0] * len(MEASURES)]
        self.partners = [0] * len(PARTNERS)
        self.closed_at = None  # the cycle both loops were first closed together
        self.streak = 0
        self.best = best  # the fewest cycles to close both, across runs

    # -- readouts --------------------------------------------------------------------------------------------------------
    def own_supply(self, side):
        return sum(n * CIRCULARITY_INVESTMENTS[m]["supply_per_unit"] for m, n in zip(MEASURES, self.owned[side]))

    def imported(self, side, cycle=None):
        cycle = self.cycle if cycle is None else cycle
        return sum(n * PARTNER_UNITS[k] for k, n in zip(PARTNERS, self.partners) if juggle_side(k, cycle) == side)

    def supply(self, side):
        return self.own_supply(side) + JUGGLE_SPILL * self.own_supply(1 - side) + self.imported(side)

    def extraction(self, side):
        return max(0.0, PRODUCTION_TARGET - self.supply(side))

    def share(self, side):
        return 1.0 - self.extraction(side) / PRODUCTION_TARGET

    def damage_fraction(self):
        return min(1.0, self.extracted / JUGGLE_DAMAGE_SCALE)

    def multiplier(self):
        return 1.0 + self.damage_fraction() * (MAX_COST_MULTIPLIER - 1.0)

    def lifetime_share(self):
        produced = 2 * PRODUCTION_TARGET * (self.cycle - 1)
        return max(0.0, (produced - self.extracted) / produced) if produced else 0.0

    def score(self):
        return self.funds + self.lifetime_share() * CIRCULARITY_BONUS_WEIGHT

    def both_closed(self):
        return self.extraction(0) <= 0 and self.extraction(1) <= 0

    def is_fresh(self):
        return (self.cycle == 1 and self.funds == JUGGLE_FUNDS and self.cats == list(DEFAULT_PAIR) and self.best is None
                and not any(self.owned[0] + self.owned[1] + self.partners))

    # -- verbs -----------------------------------------------------------------------------------------------------------
    def buy(self, side, measure):
        cost = CIRCULARITY_INVESTMENTS[measure]["cost"]
        index = MEASURES.index(measure)
        if self.funds < cost or self.owned[side][index] >= JUGGLE_MAX_BUYS:
            return False
        self.funds -= cost
        self.owned[side][index] += 1
        return True

    def buy_partner(self, kind):
        index = PARTNERS.index(kind)
        if self.funds < PARTNER_COSTS[kind] or self.partners[index] >= JUGGLE_MAX_BUYS:
            return False
        self.funds -= PARTNER_COSTS[kind]
        self.partners[index] += 1
        return True

    def next_category(self, side):
        """Before the first cycle: the next goods category the other chain is not already making."""
        if self.cycle != 1:
            return False
        choices = [c for c in GOODS_CATEGORIES if c != self.cats[1 - side]]
        self.cats[side] = choices[(choices.index(self.cats[side]) + 1) % len(choices)]
        return True

    def advance(self):
        extraction = self.extraction(0) + self.extraction(1)
        surplus = sum(max(0.0, self.supply(s) - PRODUCTION_TARGET) for s in (0, 1))
        cost = extraction * EXTRACTION_COST_PER_UNIT * self.multiplier()
        revenue = 2 * PRODUCTION_TARGET * JUGGLE_SALE_PRICE + surplus * EXPORT_PRICE_PER_UNIT
        closed = self.both_closed()
        self.funds += max(0.0, revenue - cost)  # as in the main game, a cycle never takes funds already held
        self.extracted += extraction
        self.streak = self.streak + 1 if closed else 0
        if closed and self.closed_at is None:
            self.closed_at = self.cycle
            self.best = self.cycle if self.best is None else min(self.best, self.cycle)
        self.cycle += 1


runstate.juggle = JuggleState()
panel_message = [""]


# --- save -------------------------------------------------------------------------------------------------------------
def juggle_to_save():
    """None while nothing has happened, so ordinary saves are unchanged."""
    j = runstate.juggle
    if j.is_fresh():
        return None
    return {
        "cycle": j.cycle, "funds": j.funds, "extracted": j.extracted, "cats": list(j.cats),
        "owned": [list(j.owned[0]), list(j.owned[1])], "partners": list(j.partners), "closed_at": j.closed_at,
        "streak": j.streak, "best": j.best,
    }


def _count(value, high):
    return type(value) is int and 0 <= value <= high


def _number(value, high):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and 0 <= value <= high


def _counts(raw, length):
    return isinstance(raw, list) and len(raw) == length and all(_count(v, JUGGLE_MAX_BUYS) for v in raw)


def juggle_from_save(raw):
    """A JuggleState from a saved block, or None when any part of it is wrong."""
    if not isinstance(raw, dict):
        return None
    cats, owned = raw.get("cats"), raw.get("owned")
    ok = (
        _count(raw.get("cycle"), 10**6) and raw["cycle"] >= 1 and _number(raw.get("funds"), 1e12)
        and _number(raw.get("extracted"), 1e12) and _count(raw.get("streak"), 10**6)
        and isinstance(cats, list) and len(cats) == 2 and all(isinstance(c, str) and c in GOODS_CATEGORIES for c in cats)
        and cats[0] != cats[1] and isinstance(owned, list) and len(owned) == 2
        and all(_counts(side, len(MEASURES)) for side in owned) and _counts(raw.get("partners"), len(PARTNERS))
        and all(raw.get(k) is None or (_count(raw.get(k), 10**6) and raw[k] >= 1) for k in ("closed_at", "best"))
    )
    if not ok:
        return None
    state = JuggleState(best=raw.get("best"))
    state.cycle, state.funds, state.extracted = raw["cycle"], float(raw["funds"]), float(raw["extracted"])
    state.cats, state.owned = list(cats), [list(owned[0]), list(owned[1])]
    state.partners, state.streak, state.closed_at = list(raw["partners"]), raw["streak"], raw.get("closed_at")
    return state


def load_juggle(raw):
    runstate.juggle = juggle_from_save(raw) or JuggleState()
    panel_message[0] = ""


# --- words ------------------------------------------------------------------------------------------------------------
def _letter(side):
    return "A" if side == 0 else "B"


def status_text():
    j = runstate.juggle
    best = f" Fewest cycles to close both: {j.best}." if j.best else ""
    return (
        f"Cycle {j.cycle}. Funds {j.funds:.0f} (shared). Damage {100 * j.damage_fraction():.0f}% (shared, extraction cost "
        f"x{j.multiplier():.2f}). Lifetime circular {100 * j.lifetime_share():.0f}%. Score {j.score():.0f}.{best}"
    )


def side_text(side):
    j = runstate.juggle
    spill = JUGGLE_SPILL * j.own_supply(1 - side)
    return (
        f"{100 * j.share(side):.0f}% circular: own {j.own_supply(side):.0f}, by-products from {_letter(1 - side)} "
        f"{spill:.0f}, imports {j.imported(side):.0f}; new extraction {j.extraction(side):.0f} of {PRODUCTION_TARGET:.0f}."
    )


def partner_text(kind):
    j = runstate.juggle
    owned = j.partners[PARTNERS.index(kind)]
    return (
        f"{PARTNER_LABELS[kind]}: {owned} owned, {owned * PARTNER_UNITS[kind]:.0f} units. This cycle to chain "
        f"{_letter(juggle_side(kind, j.cycle))}, next cycle to chain {_letter(juggle_side(kind, j.cycle + 1))}."
    )


def result_text():
    j = runstate.juggle
    if j.both_closed():
        return "Both loops are closed this cycle."
    if j.closed_at:
        return f"Both loops first closed together on cycle {j.closed_at}."
    return panel_message[0]


# --- panel ------------------------------------------------------------------------------------------------------------
def _element(tag, text="", class_name=None, element_id=None):
    item = document.createElement(tag)
    if element_id:
        item.id = element_id
    if class_name:
        item.className = class_name
    if text:
        item.innerText = text
    return item


def _button(parent, element_id, on_click, text=""):
    button = _element("button", text, "secondary goods-category-button", element_id)
    button.setAttribute("type", "button")
    button.addEventListener("click", create_proxy(on_click))
    parent.appendChild(button)
    return button


def _act(fn):
    def handler(event=None):
        panel_message[0] = ""
        fn()
        render_juggle()
    return handler


def _reset(event=None):
    def _do():
        runstate.juggle = JuggleState(best=runstate.juggle.best)
        panel_message[0] = "Started over."
        render_juggle()

    _confirm_dialog_ask(
        action_id="loop-juggle-reset", message="Start the two chains over? Your main chain is not affected.",
        confirm_label="Start over", on_confirm=_do,
    )


def build_juggle():
    """Makes the panel once, under the cycle note (index.html has no room for it)."""
    panel = _element("details", "", "stats-detail-toggle juggle-panel", "juggle-panel")
    panel.appendChild(_element("summary", "\u2696\ufe0f Two-chain juggling (optional mode)"))
    body = _element("div", "", "stats-detail-body")
    body.appendChild(_element(
        "p", f"Run two kinds of goods at once on one purse and one damage meter. {JUGGLE_SPILL * 100:.0f}% of what a chain "
        "invests in also reaches the other one, and each trade partner serves one side a cycle. Close both loops in the same "
        "cycle. Your main chain is not affected.", "comparison-message"))
    body.appendChild(_element("p", "", "comparison-message", "juggle-status"))
    columns = _element("div", "", "juggle-columns")
    for side in (0, 1):
        column = _element("div", "", "juggle-column")
        column.setAttribute("role", "group")
        column.setAttribute("aria-label", f"Chain {_letter(side)}")
        _button(column, f"juggle-{side}-goods", _act(lambda s=side: runstate.juggle.next_category(s)))
        column.appendChild(_element("p", "", "comparison-message", f"juggle-{side}-status"))
        for measure in MEASURES:
            _button(column, f"juggle-{side}-{measure}", _act(lambda s=side, m=measure: runstate.juggle.buy(s, m)))
        columns.appendChild(column)
    body.appendChild(columns)
    for kind in PARTNERS:
        row = _element("div", "", "juggle-partner")
        row.appendChild(_element("p", "", "comparison-message", f"juggle-{kind}-status"))
        _button(row, f"juggle-{kind}-buy", _act(lambda k=kind: runstate.juggle.buy_partner(k)))
        body.appendChild(row)
    _button(body, "juggle-advance", _act(lambda: runstate.juggle.advance()), "Advance both chains")
    _button(body, "juggle-reset", _reset, "Start the two chains over")
    result = _element("p", "", "comparison-message", "juggle-result")
    result.setAttribute("role", "status")
    body.appendChild(result)
    panel.appendChild(body)
    document.getElementById("cycle-note-row").after(panel)


def render_juggle():
    j = runstate.juggle
    document.getElementById("juggle-status").innerText = status_text()
    for side in (0, 1):
        goods = document.getElementById(f"juggle-{side}-goods")
        spec = GOODS_CATEGORIES[j.cats[side]]
        goods.innerText = f"Chain {_letter(side)}: {spec['icon']} {spec['label']}"
        goods.disabled = j.cycle != 1
        goods.title = "Change the goods (before the first cycle)."
        document.getElementById(f"juggle-{side}-status").innerText = side_text(side)
        for index, measure in enumerate(MEASURES):
            data = CIRCULARITY_INVESTMENTS[measure]
            button = document.getElementById(f"juggle-{side}-{measure}")
            button.innerText = f"{data['label']} ({data['cost']}): {j.owned[side][index]}"
            button.setAttribute("aria-label", f"Chain {_letter(side)}: buy {data['label']}, {data['cost']} funds, "
                                f"{j.owned[side][index]} owned")
            button.disabled = j.funds < data["cost"]
    for kind in PARTNERS:
        document.getElementById(f"juggle-{kind}-status").innerText = partner_text(kind)
        button = document.getElementById(f"juggle-{kind}-buy")
        button.innerText = f"Add {PARTNER_LABELS[kind]} ({PARTNER_COSTS[kind]})"
        button.disabled = j.funds < PARTNER_COSTS[kind]
    document.getElementById("juggle-result").innerText = result_text()
