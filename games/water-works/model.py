"""Water Works -- the rules: how water flows and how each voice judges a plan. Pure and deterministic (no clock, no random, no page).

A valley is a small one-way graph. `order` lists the river points and side junctions in the order water reaches them; `next[node]` is where the water left
over at that node goes. A channel ("id", from, to, capacity, cost) takes a share of the water at its start: `water * dial // 100`, never more than its
capacity, and what no channel takes stays on course. A plan is {"buy": [item ids], "dials": {channel id: 0..100 in steps of 10}}.

Parts: ("filter", "filter", cost) cleans the river water that reaches the town. (id, "well", "town"|"farm", yield, drawdown, cost) adds steady water and
takes `drawdown` units away from the marsh. (id, "reservoir", node, hold, release, cost) holds back `hold` units in a normal year and adds `release` in a
dry year.
"""

STEP = 10
YEARS = ("normal", "dry")
VOICE_ORDER = ("town", "farm", "wild", "down", "clerk")
TROUBLED, WARY, CONTENT = 0, 1, 2
NOTHING, SETTLED, COMMON, FAIR = 0, 1, 2, 3
STAMP_NAMES = ("Not settled", "Settled", "Common ground", "Fair share")


def near(need):
    """The least that still counts as "just under" (Wary) for a need."""
    return need - max(1, need // 4)


def spare(budget):
    """What the clerk likes to see left over: a tenth of the budget, rounded up."""
    return (budget + 9) // 10


def limit(budget):
    """The most the works may ever cost (borrowing above the budget is allowed up to here, and the clerk minds)."""
    return budget * 3 // 2


def channel_ids(valley):
    return [c[0] for c in valley["channels"]]


def costs(valley):
    out = {c[0]: c[4] for c in valley["channels"]}
    out.update({p[0]: p[-1] for p in valley["parts"]})
    return out


def cost(valley, buy):
    table = costs(valley)
    return sum(table[i] for i in buy if i in table)


def clean(valley, plan):
    """A plan made safe: known items only, within the borrowing limit, dials in steps and never above 100 at one fork."""
    plan = plan if isinstance(plan, dict) else {}
    table = costs(valley)
    buy, total = [], 0
    wanted = plan.get("buy") if isinstance(plan.get("buy"), list) else []
    for item in wanted:
        if isinstance(item, str) and item in table and item not in buy and total + table[item] <= limit(valley["budget"]):
            buy.append(item)
            total += table[item]
    dials = plan.get("dials") if isinstance(plan.get("dials"), dict) else {}
    out, used = {}, {}
    for cid, start, _to, _cap, _cost in valley["channels"]:
        if cid not in buy:
            continue
        value = dials.get(cid)
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
            value = 0
        value = min(value - value % STEP, 100 - used.get(start, 0))
        used[start] = used.get(start, 0) + value
        out[cid] = value
    return {"buy": buy, "dials": out}


def flow(valley, buy, dials, year="normal"):
    """Returns (arrived, taken): water reaching every node, and the water in every channel and river stretch ("river:node")."""
    water = {valley["order"][0]: valley["supply" if year == "normal" else "dry"]}
    taken = {}
    reservoirs = {p[2]: p for p in valley["parts"] if p[1] == "reservoir" and p[0] in buy}
    for node in valley["order"]:
        amount = water.get(node, 0)
        if node in reservoirs:
            part = reservoirs[node]
            if year == "normal":
                amount -= min(part[3], amount)
            else:
                amount += part[4]
        water[node] = amount
        used = 0
        for cid, start, to, cap, _cost in valley["channels"]:
            if start != node or cid not in buy:
                continue
            share = min(amount * dials.get(cid, 0) // 100, cap, amount - used)
            water[to] = water.get(to, 0) + share
            taken[cid] = share
            used += share
        onward = valley["next"].get(node)
        if onward:
            water[onward] = water.get(onward, 0) + amount - used
            taken["river:" + node] = amount - used
    return water, taken


def wells(valley, buy, at):
    return sum(p[3] for p in valley["parts"] if p[1] == "well" and p[2] == at and p[0] in buy)


def drawdown(valley, buy):
    return sum(p[4] for p in valley["parts"] if p[1] == "well" and p[0] in buy)


def measure(valley, voice, buy, arrived):
    """What one voice counts, in water units (the clerk counts money)."""
    if voice == "town":
        piped = arrived.get("town", 0) if "filter" in buy else 0
        return piped + wells(valley, buy, "town")
    if voice == "farm":
        return sum(v for k, v in arrived.items() if k.startswith("farm")) + wells(valley, buy, "farm")
    if voice == "wild":
        return max(0, arrived.get("marsh", 0) - drawdown(valley, buy))
    if voice == "down":
        return arrived.get("end", 0)
    return cost(valley, buy)


def level(valley, voice, amount):
    if voice == "clerk":
        budget = valley["budget"]
        return CONTENT if amount <= budget - spare(budget) else (WARY if amount <= budget else TROUBLED)
    need = valley["needs"][voice]
    return CONTENT if amount >= need else (WARY if amount >= near(need) else TROUBLED)


def voices(valley):
    return [v for v in VOICE_ORDER if v == "clerk" or v in valley["needs"]]


def judge(valley, plan):
    """{"voices": {voice: {"normal": level, "dry": level, "have": amount, "dry_have": amount}}, "stamp": 0..3, "both": bool, "cost": n}"""
    buy, dials = plan["buy"], plan["dials"]
    years = {}
    for year in YEARS:
        years[year] = flow(valley, buy, dials, year)[0]
    out = {}
    for voice in voices(valley):
        have = measure(valley, voice, buy, years["normal"])
        dry_have = measure(valley, voice, buy, years["dry"])
        out[voice] = {"have": have, "dry_have": dry_have, "normal": level(valley, voice, have), "dry": level(valley, voice, dry_have)}
    stamp = NOTHING
    if all(v["normal"] >= WARY for v in out.values()):
        stamp = SETTLED
        if all(v["dry"] >= WARY for v in out.values()):
            stamp = FAIR if all(v["normal"] == CONTENT for v in out.values()) else COMMON
    both = stamp == FAIR and all(v["dry"] == CONTENT for v in out.values())
    return {"voices": out, "stamp": stamp, "both": both, "cost": cost(valley, buy)}


def badge(entry):
    """The plan's headline word for one voice: Content when met in both years, Troubled when clearly unmet in a normal year, Wary otherwise."""
    if entry["normal"] == CONTENT and entry["dry"] == CONTENT:
        return CONTENT
    return TROUBLED if entry["normal"] == TROUBLED else WARY
