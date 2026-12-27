"""The customs of an evening (rules about the order candles are lit in), judged on a half-finished order, and the search for every order. No DOM.

An evening has `candles` ({"name", "height": 1 short, 2 middle, 3 tall}) standing in places 0, 1, 2... around the table, `ring` (True when the first
and last places are neighbours too) and `rules`. An order is a list of places."""

HEIGHTS = {1: "short", 2: "middle", 3: "tall"}


def beside(evening, a, b):
    n = len(evening["candles"])
    return abs(a - b) == 1 or (evening["ring"] and abs(a - b) == n - 1)


def neighbours(evening, a):
    return [b for b in range(len(evening["candles"])) if b != a and beside(evening, a, b)]


def judge(evening, rule, order):
    """'broken' when no way of finishing `order` can keep the rule (as far as this rule alone can tell), 'kept' once it is safely kept,
    'waiting' otherwise."""
    n, kind = len(evening["candles"]), rule["t"]
    done = len(order) == n
    at = {p: i for i, p in enumerate(order)}
    a, b = rule.get("a"), rule.get("b")
    height = [c["height"] for c in evening["candles"]]
    if kind == "first":
        return "waiting" if not order else ("kept" if order[0] == a else "broken")
    if kind == "nth":
        k = rule["n"] - 1
        if a in at:
            return "kept" if at[a] == k else "broken"
        return "broken" if len(order) > k else "waiting"
    if kind == "last":
        if a in at:
            return "kept" if at[a] == n - 1 else "broken"
        return "waiting"
    if kind == "before":
        if b in at and (a not in at or at[a] > at[b]):
            return "broken"
        return "kept" if b in at or (done and a in at) else "waiting"
    if kind == "next":
        if a in at and b in at:
            return "kept" if at[b] == at[a] + 1 else "broken"
        if b in at or (a in at and len(order) > at[a] + 1):
            return "broken"
        return "waiting"
    if kind == "gap":
        k = rule["k"] + 1
        if a in at and b in at:
            return "kept" if abs(at[a] - at[b]) == k else "broken"
        one = at.get(a, at.get(b))
        if one is None:
            return "waiting"
        if len(order) > one + k or (one + k >= n and one - k < 0):
            return "broken"
        return "waiting"
    if kind == "flank":
        near = neighbours(evening, a)
        if a in at:
            return "kept" if all(x in at and at[x] < at[a] for x in near) else "broken"
        return "waiting"
    if kind == "apart":
        if any(beside(evening, x, y) for x, y in zip(order, order[1:])):
            return "broken"
        return "kept" if done else "waiting"
    if kind == "no_tall_pair":
        if any(height[x] == 3 and height[y] == 3 for x, y in zip(order, order[1:])):
            return "broken"
        return "kept" if done else "waiting"
    if kind == "short_first":
        seen_tall = False
        for x in order:
            seen_tall = seen_tall or height[x] == 3
            if seen_tall and height[x] == 1:
                return "broken"
        if seen_tall and any(height[x] == 1 and x not in at for x in range(n)):
            return "broken"
        return "kept" if done else "waiting"
    if kind == "step":
        if any(abs(height[x] - height[y]) == 0 for x, y in zip(order, order[1:])):
            return "broken"
        return "kept" if done else "waiting"
    raise ValueError(kind)


def all_kept(evening, order):
    return len(order) == len(evening["candles"]) and all(judge(evening, r, order) == "kept" for r in evening["rules"])


def solutions(evening, cap=2):
    n, out, order = len(evening["candles"]), [], []

    def step():
        if len(out) >= cap:
            return
        if len(order) == n:
            out.append(list(order))
            return
        for p in range(n):
            if p not in order:
                order.append(p)
                if all(judge(evening, r, order) != "broken" for r in evening["rules"]):
                    step()
                order.pop()

    step()
    return out


def words(evening, rule):
    """The custom as one sentence."""
    text = _sentence(evening, rule)
    return text[0].upper() + text[1:]


def _sentence(evening, rule):
    name = lambda p: "the %s candle" % evening["candles"][p]["name"]
    kind = rule["t"]
    if kind == "first":
        return "%s is lit first." % name(rule["a"])
    if kind == "last":
        return "%s is lit last." % name(rule["a"])
    if kind == "nth":
        return "%s is lit %s." % (name(rule["a"]), {2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh"}[rule["n"]])
    if kind == "before":
        return "%s is lit some time before %s." % (name(rule["a"]), name(rule["b"]))
    if kind == "next":
        return "%s is lit straight after %s." % (name(rule["b"]), name(rule["a"]))
    if kind == "gap":
        count = {1: "exactly one candle is", 2: "exactly two candles are", 3: "exactly three candles are"}[rule["k"]]
        return "Between %s and %s, %s lit." % (name(rule["a"]), name(rule["b"]), count)
    if kind == "flank":
        return "Both candles standing beside %s are lit before it." % name(rule["a"])
    return {"apart": "Never light a candle that stands beside the one just lit.",
            "no_tall_pair": "Two tall candles are never lit one straight after the other.",
            "short_first": "Every short candle is lit before any tall one.",
            "step": "Two candles of the same height are never lit one straight after the other."}[kind]
