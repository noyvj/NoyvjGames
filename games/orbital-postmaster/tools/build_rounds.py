"""Builds rounds.py, the 36 campaign rounds. Each candidate comes from a fixed seed, so running this again gives the same file.

    /usr/bin/python3 games/orbital-postmaster/tools/build_rounds.py

A candidate is kept only when the search can finish it, every named station is called at, and the sector's quirks matter: a plan made for the
same map with the quirks switched off (or with a rack instead of a chute, in the first sector) does not finish the real round.

Rebuilding changes stations and parcels, which would upset a saved half-finished plan: add rounds under new ids rather than rebuild."""

import pprint
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.append(str(GAME.parent.parent / "shared"))

import maker  # noqa: E402
import network  # noqa: E402
import seed  # noqa: E402
import sim  # noqa: E402
import solver  # noqa: E402

SECTORS = (
    ("s1", "Home Ring", "The chute: last in, first out. Watch what ends up on top."),
    ("s2", "Shutter Belt", "Shutter docks only open on even hops. Count your way there."),
    ("s3", "Tumbling Yard", "Drums turn the chute over and cranes load from the bottom."),
    ("s4", "Quiet Reach", "Some stations cannot bear noise, and some charge for every crate."),
    ("s5", "Cold Run", "Cold parcels do not keep. Plan around the ice houses."),
    ("s6", "Far Exchange", "Hoarders, one-way lanes and everything at once."),
)

# (title, thank-you note, spec). "kinds" may name a station or a kind of quirk.
R = []


def add(title, note, **spec):
    R.append((title, note, spec))


# ---- Home Ring: the chute and the first depot -------------------------------------------------------------------------
add("First bag of the morning", "Arrived while the kettle was still warm. Thank you.", stations=5, kinds=["harbour", "tansy"], parcels=2, cap=2,
    extra=1, hops=(2, 5), rack=False)
add("Two for the ring", "Both came in the order I wanted. Fancy that.", stations=5, kinds=["cowslip", "merrow"], parcels=3, cap=2, extra=1,
    hops=(3, 7), rack=True)
add("Top of the pile", "You found it under everything. I did not think you would.", stations=5, kinds=["quill", "larkspur"], parcels=3, cap=2,
    extra=1, hops=(4, 8), rack=True)
add("Fill her up", "Mo says the tank has never looked so empty.", stations=6, kinds=["cinder", "harbour", "tansy"], parcels=3, cap=2, extra=1,
    hops=(4, 9), rack=True)
add("The long way past the pumps", "The honey survived the detour. So did you.", stations=6, kinds=["gourd", "quill"], parcels=3, cap=3,
    extra=1, hops=(4, 9), rack=True)
add("Three deep", "All of it, the right way up. I am putting this on the wall.", stations=6, kinds=["saffron", "merrow"], parcels=4, cap=3,
    extra=1, hops=(5, 10), rack=True)
# ---- Shutter Belt -----------------------------------------------------------------------------------------------------
add("Knock on an even number", "The shutter opened on the first try. Do not tell Dunk.", stations=5, kinds=["blink"], parcels=2, cap=2,
    extra=2, hops=(3, 7), need=["shutter"])
add("The stitch count", "Forty-two stitches, then you. Perfect.", stations=6, kinds=["lattice", "larkspur"], parcels=3, cap=2, extra=2,
    hops=(4, 8), need=["shutter"])
add("Pendulum swing", "I had given up on this parcel twice.", stations=6, kinds=["pendulum", "cinder"], parcels=3, cap=2, extra=2,
    hops=(4, 9), need=["shutter"])
add("Two shutters", "Noor and Aurelio now argue about who saw you first.", stations=6, kinds=["blink", "lattice"], parcels=3, cap=2, extra=2,
    hops=(5, 9), need=["shutter"])
add("Odd one out", "You went the long way round on purpose. Clever.", stations=6, kinds=["pendulum", "gourd", "cowslip"], parcels=3, cap=3,
    extra=2, hops=(5, 10), need=["shutter"])
add("Belt shift", "A whole belt of shutters and not one bruise.", stations=7, kinds=["blink", "lattice", "saffron"], parcels=4, cap=3,
    extra=1, hops=(6, 11), need=["shutter"])
# ---- Tumbling Yard ----------------------------------------------------------------------------------------------------
add("Head over heels", "The drum did half your sorting. Kestrel wants a cut.", stations=5, kinds=["tumble"], parcels=3, cap=3, extra=2,
    hops=(3, 8), need=["drum"])
add("From the bottom", "Tibor approves of your stacking.", stations=5, kinds=["hoist"], parcels=3, cap=3, extra=2, hops=(3, 8),
    need=["crane"])
add("Lantern lift", "The crane bowed. Ysolde swears it did.", stations=6, kinds=["derrick", "merrow"], parcels=3, cap=2, extra=2,
    hops=(4, 9), need=["crane"])
add("Whirligig", "Marl found a button in the chute and is keeping it.", stations=6, kinds=["whirl", "tansy"], parcels=4, cap=3, extra=2,
    hops=(4, 10), need=["drum"])
add("Spin, then stack", "Right way round, wrong way round, right again.", stations=7, kinds=["tumble", "derrick"], parcels=4, cap=3, extra=1,
    hops=(5, 11), need=["drum", "crane"])
add("The full tumble", "Nobody else would have taken that order on.", stations=7, kinds=["whirl", "hoist", "cinder"], parcels=4, cap=3,
    extra=1, hops=(6, 11), need=["drum", "crane"])
# ---- Quiet Reach ------------------------------------------------------------------------------------------------------
add("Indoor voices", "Not one clang. Sister Vale smiled.", stations=5, kinds=["hush", "harbour"], parcels=3, loud=1, cap=2, extra=2,
    hops=(3, 8), need=["quiet"])
add("Pay at the post", "Exact change, in fuel. Grisk is delighted.", stations=5, kinds=["ledger"], parcels=3, cap=3, extra=2, hops=(3, 8),
    need=["toll"], tank=30)
add("The library rule", "Read the sign, obeyed the sign. A first.", stations=6, kinds=["velvet", "quill"], parcels=3, loud=1, cap=2, extra=2,
    hops=(4, 9), need=["quiet"])
add("Voluntary contribution", "Perpetua calls you generous. You had no choice.", stations=6, kinds=["tally", "cowslip", "gourd"], parcels=4,
    cap=3, extra=2, hops=(4, 10), need=["toll"])
add("Hush money", "Quiet and paid up. The dream customer.", stations=6, kinds=["hush", "ledger"], parcels=3, loud=1, cap=3, extra=2,
    hops=(5, 10), need=["quiet", "toll"])
add("Crickets on board", "They chirped the whole way, just not here.", stations=7, kinds=["velvet", "tally", "saffron"], parcels=4, loud=1,
    cap=3, extra=1, hops=(5, 11), need=["quiet", "toll"])
# ---- Cold Run ---------------------------------------------------------------------------------------------------------
add("Still cold", "The starter is alive and has a new name.", stations=6, kinds=["frost", "larkspur"], parcels=2, cold=1, cap=2, extra=1,
    hops=(4, 9), need=["ice"])
add("Melon weather", "Crisp. I ate it standing in the airlock.", stations=6, kinds=["rime", "tansy"], parcels=3, cold=1, cap=2, extra=1,
    hops=(4, 9), need=["ice"])
add("Cellar stop", "Anneke lent you a coat and you gave it back.", stations=6, kinds=["frost", "cinder"], parcels=3, cold=2, cap=2, extra=2,
    hops=(5, 10), need=["ice"])
add("Cheese against the clock", "No clock here, only hops. You counted them.", stations=6, kinds=["rime", "blink"], parcels=3, cold=1, cap=3,
    extra=2, hops=(5, 10), need=["ice", "shutter"])
add("Frosted drum", "Cold, upside down and on time.", stations=7, kinds=["frost", "tumble"], parcels=4, cold=2, cap=3, extra=1,
    hops=(5, 11), need=["ice", "drum"])
add("The whole cold chain", "Every jar arrived cold enough to stick to.", stations=7, kinds=["rime", "derrick", "gourd"], parcels=4, cold=2,
    cap=3, extra=1, hops=(6, 11), need=["ice", "crane"])
# ---- Far Exchange -----------------------------------------------------------------------------------------------------
add("Something for Corvin", "Well. Now I suppose you can take mine.", stations=5, kinds=["magpie"], parcels=3, cap=2, extra=2, hops=(3, 8),
    need=["hoard"])
add("The good mail", "It had not come yet. Then it did.", stations=6, kinds=["squirrel", "cowslip"], parcels=3, cap=2, extra=2, hops=(4, 9),
    need=["hoard"])
add("One way out", "You cannot go back that way, and you did not try.", stations=7, kinds=["merrow", "pendulum", "saffron"], parcels=4, cap=3,
    extra=1, oneway=2, hops=(5, 11), need=["shutter"])
add("Traded favours", "Old Corvin gave you a biscuit. Keep that quiet.", stations=7, kinds=["magpie", "hoist", "cinder"], parcels=4, cap=3,
    extra=1, oneway=1, hops=(5, 11), need=["hoard", "crane"])
add("The crooked exchange", "I did not think this could be done in one tank.", stations=7, kinds=["squirrel", "whirl", "tally"], parcels=4,
    cap=3, extra=1, oneway=1, hops=(6, 12), need=["hoard", "drum", "toll"])
add("Last post to the far side", "Everything, everyone, and home for tea.", stations=8, kinds=["magpie", "hush", "frost", "cinder"],
    parcels=5, cold=1, loud=1, cap=3, extra=1, oneway=1, hops=(7, 14), need=["hoard", "quiet"])


def matters(rnd, best, kind):
    """Does quirk `kind` change this round? A plan made with that quirk switched off must not finish the real one."""
    saved = dict(network.BY_ID)
    for sid, st in saved.items():
        if st["kind"] == kind:
            network.BY_ID[sid] = dict(st, kind="plain")
    tags = [p["tag"] for p in rnd["parcels"]]
    for p in rnd["parcels"]:
        if kind == "quiet" and p["tag"] == "loud":
            p["tag"] = ""
    try:
        other = solver.solve(rnd, limit=120000)
    finally:
        network.BY_ID.update(saved)
        for p, tag in zip(rnd["parcels"], tags):
            p["tag"] = tag
    if kind == "ice":            # with the ice house switched off the round must get dearer, or impossible
        return other is None or other["fuel"] > best["fuel"]
    if other is None:
        return False
    frames, tug = sim.run(rnd, other["stops"])
    return bool(frames[-1]["fail"]) or not tug.all_done(rnd) or tug.spent > best["fuel"]


def build(number, title, note, spec):
    for attempt in range(4000):
        rng = seed.rng("orbital-postmaster:campaign:%d:%d" % (number, attempt))
        rnd = maker.draft(rng, spec)
        lo, hi = spec["hops"]
        best = solver.solve(rnd, limit=60000, max_hops=hi)
        if not best or not lo <= best["hops"] <= hi:
            continue
        # fuel matters: the tank is only a little bigger than the best plan needs
        rnd["tank"] = max(4, maker.trim_tank(rnd, best, 2))
        best = solver.solve(rnd, limit=120000, max_hops=hi + 2)
        if not best or not lo <= best["hops"] <= hi + 2:
            continue
        called = {s for s, _l in best["stops"]}
        named = [k for k in spec["kinds"] if k in network.BY_ID]
        if any(s not in called for s in named):
            continue
        if spec.get("rack"):
            loose = solver.solve(rnd, rack=True, limit=60000, max_hops=hi)
            if loose:
                frames, tug = sim.run(rnd, loose["stops"])
                if tug.all_done(rnd) and not frames[-1]["fail"] and tug.spent <= best["fuel"]:
                    continue
        if not all(matters(rnd, best, kind) for kind in spec.get("need", ())):
            continue
        rnd.update({"id": "r%d-%d" % (number // 6 + 1, number % 6 + 1), "sector": "s%d" % (number // 6 + 1), "title": title, "note": note,
                    "par": best["fuel"], "ref": best["stops"]})
        return rnd, attempt
    raise SystemExit("no round for %r" % title)


def main():
    assert len(R) == 36
    rounds = []
    for number, (title, note, spec) in enumerate(R):
        rnd, attempt = build(number, title, note, spec)
        print(rnd["id"], title, "attempt", attempt, "par", rnd["par"], "hops", len(rnd["ref"]) - 1, "tank", rnd["tank"], flush=True)
        rounds.append(rnd)
    text = ('"""GENERATED by tools/build_rounds.py -- do not edit. The 36 campaign rounds, each with its fewest-fuel plan (`ref`, `par`)."""\n\n'
            "SECTORS = %s\n\n" % pprint.pformat(SECTORS, width=140)
            + "ROUNDS = (\n" + "".join("    %s,\n" % pprint.pformat(r, width=140, sort_dicts=False).replace("\n", "\n    ") for r in rounds) + ")\n")
    (GAME / "rounds.py").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
