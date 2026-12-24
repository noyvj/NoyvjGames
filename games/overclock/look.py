"""Overclock -- read-only questions the page asks while you point at something: what would happen if ... Nothing here changes the game;
every answer is worked out on a copy of the fight with the same rules the game plays by."""

import json

from engine import Fight, new_slot
from view import forecast, slot_rows
from words import name_of, turn_lines


def preview_fight(game):
    """The fight in progress, or the one a refit is about to start. None on the sector chart."""
    run = game.run
    if not run or run.phase not in ("refit", "fight"):
        return None
    if run.fight is not None:
        return run.fight
    from content import CONTENT
    ship = CONTENT.ships[run.ship]
    return Fight(run.ring, run.current["enemy"], run.difficulty, ship["swaps"], run.hull, run.current["hp"])


def intent(game, k, overclock):
    """What the enemy's k-th coming action (0 is the next one) does if you fire this ring as it stands, without swapping again.
    Overclock applies to this turn only."""
    fight = preview_fight(game)
    if fight is None or isinstance(k, bool) or not isinstance(k, int) or not 0 <= k <= 4:
        return None
    trial = fight.clone()
    log = []
    for turn in range(k + 1):
        before_hull, before_shield = trial.hull, trial.shield
        log = []
        trial.fire(overclock and turn == 0 and not trial.ring[0][2], log)
        if trial.outcome == "won" and turn < k:
            return {"title": "Never happens", "lines": ["Your ring wins the fight before this."]}
        if trial.outcome == "lost" and turn < k:
            return {"title": "Never reached", "lines": ["Your hull would give out before this."]}
    title = "This turn" if k == 0 else "In %d turns" % (k + 1)
    lines = turn_lines(log)
    enemy_part = [t for t in lines if t.startswith(("You take", "Flare", "Enemy repairs", "Enemy shield", "Enemy is", "The decoy",
                                                    "Meltdown")) or t.endswith("is jammed.")]
    if trial.outcome == "won":
        enemy_part = ["Your ring wins the fight first: no hit lands."]
    if not enemy_part:
        enemy_part = ["Nothing happens to you."]
    out = enemy_part + ["Hull %d to %d." % (before_hull, trial.hull), "Shield going in %d, heat after %d." % (before_shield, trial.heat),
                        "Enemy hull after: %d." % trial.enemy_hp]
    if trial.outcome == "lost":
        out.append("Your hull gives out here.")
    return {"title": title, "lines": out, "note": "If you keep this ring and make no more swaps."}


def _ring_on_chart(game):
    """The ring on the sector chart against a plain unarmoured target, so a module can still be asked about."""
    from content import CONTENT
    ship = game.progress.ship
    return Fight(game.progress.ring_for(ship), "picket", swaps=CONTENT.ships[ship]["swaps"])


def neighbour_lines(ring, i):
    """What the modules beside slot `i` do for it, and what it does for them."""
    n = len(ring)
    mid, before, after = ring[i][0], ring[i - 1], ring[(i + 1) % n]
    lines = []
    if ring[i][2]:
        lines.append("Offline: it skips its next turn.")
    if before[0] == "amplifier" and not before[2]:
        lines.append("Boosted by the Amp before it: half again as strong.")
    cool = any(o[0] == "coolant" and not o[2] for o in (before, after))
    if cool:
        lines.append("Coolant beside it: overclock costs 1 less heat.")
    if mid == "amplifier" and not ring[i][2]:
        lines.append("Boosts %s, the module after it." % name_of(after[0]))
    if mid == "coolant" and not ring[i][2]:
        lines.append("Makes %s and %s cheaper to overclock." % (name_of(before[0]), name_of(after[0])))
    if mid == "radiator" and not ring[i][2]:
        lines.append("While aboard, heat falls 1 faster.")
    if not lines:
        lines.append("No neighbour changes it, and it changes none.")
    return lines


def slot(game, i):
    """A module's card: what it is, what its neighbours change and what firing it now would do."""
    from content import CONTENT
    fight = preview_fight(game) or _ring_on_chart(game)
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(fight.ring):
        return None
    spec = CONTENT.modules[fight.ring[i][0]]
    lines = [spec["text"]] + neighbour_lines(fight.ring, i)
    if spec["id"] == "capacitor" and game.run:
        lines.append("Charge now: %d of %d." % (fight.ring[i][1], spec["max_charge"]))
    offline = fight.ring[i][2]
    plain = []
    fight.preview_fire(i, False, plain)
    lines.append("Fire it now: " + " ".join(turn_lines(plain)))
    if not offline:
        over = []
        fight.preview_fire(i, True, over)
        lines.append("Overclocked: " + " ".join(turn_lines(over)))
    note = "Against %s." % CONTENT.enemies[fight.enemy]["name"] if preview_fight(game) else "Against a plain unarmoured target."
    return {"title": "Slot %d: %s" % (i + 1, spec["name"]), "lines": lines, "note": note}


def arrange(game, a, b, module):
    """What the neighbour effects would be after a move: swap slots `a` and `b`, or put `module` in slot `b`."""
    from content import CONTENT
    real = preview_fight(game)
    trial = (real or _ring_on_chart(game)).clone()
    n = len(trial.ring)

    def whole(i):
        return isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n

    if module is not None:
        if module not in CONTENT.modules or not whole(b):
            return None
        trial.ring[b] = new_slot(module)
    else:
        if not whole(a) or not whole(b) or a == b:
            return None
        trial.ring[a], trial.ring[b] = trial.ring[b], trial.ring[a]
    rows = slot_rows(trial.ring)
    amp = [i for i, row in enumerate(rows) if row["amp"]]
    cheap = [i for i, row in enumerate(rows) if row["cheap"]]

    def named(found):
        return ", ".join("%s (slot %d)" % (rows[i]["name"], i + 1) for i in found) or "nothing"

    lines = ["%s goes to slot %d." % (rows[b]["name"], b + 1), "Amp would boost: %s." % named(amp),
             "Coolant would make cheaper: %s." % named(cheap)]
    if real is not None and game.run.phase == "fight":
        lines.append("Then firing: " + forecast(trial, False)["text"])
    return {"title": "If you drop it here", "lines": lines, "amp": amp, "cheap": cheap}


FIGURES = (("damage", "Damage"), ("shield", "Shield"), ("cool", "Cools"), ("heal", "Mends hull"), ("per_charge", "Damage per charge"),
           ("max_charge", "Most charge"), ("mark", "Mark per firing"), ("max_mark", "Most mark"), ("vent", "Vents up to"), ("per_heat", "Damage per heat vented"),
           ("self_heat", "Heat it adds itself"), ("oc_heat", "Overclock heat"))


def catalogue(game):
    """Every module: its figures, whether you have found (unlocked) it, whether it has fired, where it sits and how to get it."""
    from content import CONTENT
    progress = game.progress
    owned = progress.owned_modules()
    ring = game.run.ring if game.run else progress.ring_for(progress.ship)
    nodes = {n["effect"].partition(":")[2]: n for n in CONTENT.tree["nodes"] if n["effect"].startswith("module:")}
    labels = {n["id"]: n["label"] for n in CONTENT.tree["nodes"]}
    rows = []
    for m in CONTENT.module_rows:
        node = nodes.get(m["id"])
        if node is None:
            how = "Aboard from the start."
        else:
            needs = ", after " + " and ".join(labels[r] for r in node.get("requires", [])) if node.get("requires") else ""
            how = "Unlocked in Unlocks for %d cores%s." % (node["cost"], needs)
        rows.append({"id": m["id"], "name": m["name"], "kind": m["kind"], "text": m["text"], "found": m["id"] in owned,
                     "fired": m["id"] in progress.fired, "on_ring": ring.count(m["id"]), "how": how,
                     "figures": ["%s %d" % (label, m[key]) for key, label in FIGURES if key in m]})
    return {"modules": rows, "found": sum(1 for r in rows if r["found"]), "total": len(rows)}


def answer(game, request_json):
    try:
        request = json.loads(request_json)
        about = request.get("about")
    except (TypeError, ValueError, AttributeError):
        return json.dumps(None)
    if about == "arrange":
        return json.dumps(arrange(game, request.get("a"), request.get("b"), request.get("module")))
    if about == "catalogue":
        return json.dumps(catalogue(game))
    if about == "slot":
        return json.dumps(slot(game, request.get("i")))
    if about == "intent":
        return json.dumps(intent(game, request.get("k"), request.get("overclock") is True))
    return json.dumps(None)
