"""Robot Line's mechanics: share a product's jobs out between stations along a belt. Pure functions, no DOM.

A station of one kind can do jobs of its skills, up to its capacity of work. A job may only be done once the jobs it needs are done: on an earlier station,
or on the same one. The belt holds a limited number of stations."""


def job(level, jid):
    return next(j for j in level["jobs"] if j["id"] == jid)


def kind(level, kid):
    return next(k for k in level["kinds"] if k["id"] == kid)


def load(level, station):
    return sum(job(level, j)["work"] for j in station["jobs"])


def cost(level, belt):
    return sum(kind(level, s["kind"])["cost"] for s in belt)


def placed(belt):
    return {j: at for at, s in enumerate(belt) for j in s["jobs"]}


def early(level, belt):
    """[(job, the job it needs)] where the needed one is not yet done when the job is."""
    where = placed(belt)
    out = []
    for jid, at in where.items():
        for need in level["after"].get(jid, []):
            if where.get(need, len(belt)) > at:
                out.append((jid, need))
    return out


def over(level, belt):
    return [at for at, s in enumerate(belt) if load(level, s) > kind(level, s["kind"])["capacity"]]


def complete(level, belt):
    return len(placed(belt)) == len(level["jobs"]) and len(belt) <= level["belt"] and not early(level, belt) and not over(level, belt)


def cheapest(level):
    """The cheapest complete belt as [{"kind", "jobs"}], or None. Tries every way of filling station after station."""
    ids = [j["id"] for j in level["jobs"]]
    n = len(ids)
    work = [j["work"] for j in level["jobs"]]
    needs = [sum(1 << ids.index(x) for x in level["after"].get(i, [])) for i in ids]
    loads = [sum(work[i] for i in range(n) if m >> i & 1) for m in range(1 << n)]
    able = [sum(1 << i for i, j in enumerate(level["jobs"]) if j["skill"] in k["skills"]) for k in level["kinds"]]

    def closed(done, more):
        both = done | more
        return all(not needs[i] & ~both for i in range(n) if more >> i & 1)

    best = {0: (0, [])}                        # jobs done -> (cost, stations), one station longer each round
    found = None
    full = (1 << n) - 1
    for _ in range(level["belt"]):
        nxt = {}
        for done, (spent, belt) in best.items():
            rest = full & ~done
            for k, station in enumerate(level["kinds"]):
                options = rest & able[k]
                more = options
                while more:
                    if loads[more] <= station["capacity"] and closed(done, more):
                        price = spent + station["cost"]
                        key = done | more
                        if key not in nxt or price < nxt[key][0]:
                            nxt[key] = (price, belt + [(k, more)])
                    more = (more - 1) & options
        best = nxt
        if full in best and (found is None or best[full][0] < found[0]):
            found = best[full]
    if found is None:
        return None
    return [{"kind": level["kinds"][k]["id"], "jobs": [ids[i] for i in range(n) if m >> i & 1]} for k, m in found[1]]
