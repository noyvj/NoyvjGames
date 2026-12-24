"""Binary Bakery -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  slip {id}               take a slip off the spike
  chapter {number}        look at another part of the spike (1 up)
  flip {row, i}           flip switch i (0 is the leftmost) of row `row`
  clear                   start this slip again: switches back, flips and rings back to none
  ring                    ring the bell: serve the slip if it is right
  hint                    open the next step of this slip's hint ladder (nudge, hint, answer); free
  set_answer              set every switch to the answer (only after the answer step has been opened)
  next                    the next slip not yet served (at the Practice Counter: the next practice slip)
  practice_start {seed, trays}
                          open the Practice Counter on a seed code with 4, 6 or 8 trays
  practice_stop           back to the order slips
  difficulty {level}      easy | normal | hard (never saved; only changes the suggestion ladder)
  reset                   start the whole bakery over
"""

import json

import bakebook
import hints
import info
import orders
import practice
import solver
import state as states
import view as views

game = states.State()
difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "counter": views.counter(game), "spike": views.spike(game), "totals": totals(), "tally": dict(game.tally),
           "hint": views.hint_box(game, hints.TOP_RUNG[difficulty]), "difficulty": difficulty, "book": views.book(game), "goals": views.goals(game), "practice": views.practice_box(game), "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def totals():
    return {"served": len(game.served), "total": orders.TOTAL, "flips": game.tally["flips"], "bakes": len(game.bakes()), "bakes_total": bakebook.TOTAL,
            "practice": game.practice_count()}


def take(order_id):
    if game.practice:
        game.practice["on"] = False
    game.current = order_id
    game.chapter = game.order["chapter"]


def flip(row, i):
    order = game.order
    if states.whole(row, 0, len(order["rows"]) - 1) is None or states.whole(i, 0, len(order["rows"][row]["trays"]) - 1) is None:
        return view("There is no such switch.", ok=False)
    spec = order["rows"][row]
    if spec["fixed"] is not None:
        return view("That row is already baked. It cannot change.", ok=False)
    if i in spec["stuck"]:
        return view("That switch is stuck %s. It will not move." % ("on" if spec["stuck"][i] else "off"), ok=False)
    work = game.touch(order)
    if work["done"]:
        return view("This order is in the drawer. Press Make it again to flip these switches.", ok=False)
    setting = list(work["switches"][row])
    setting[i] = 1 - setting[i]
    work["switches"][row] = tuple(setting)
    work["flips"] += 1
    game.tally["flips"] += 1
    return view("%d tray %s." % (spec["trays"][i], "on" if setting[i] else "off"))


def wrong_words(order, settings):
    made = orders.counts(order, settings)
    kind = order["kind"]
    if kind == "add":
        return "altogether that is %d, and the slip asks for %d" % (sum(made), order["total"])
    if kind == "batch":
        return "the rows bake %d and %d, and the bags are %d and %d" % (tuple(made) + tuple(order["bags"]))
    if kind in ("letter", "hex"):
        off = [str(i + 1) for i, (count, row) in enumerate(zip(made, order["rows"])) if count != row["target"]]
        return "row %s does not match yet" % " and ".join(off)
    return "this bakes %d, and the slip asks for %d" % (made[0], order["target"])


def ring():
    order = game.order
    work = game.touch(order)
    if work["done"]:
        return view("Already in the drawer. Thank you.", ok=False)
    work["rings"] += 1
    game.tally["rings"] += 1
    if not orders.filled(order, work["switches"]):
        return view("The bell stays quiet: %s. Nothing is lost." % wrong_words(order, work["switches"]), ok=False)
    first = game.serve(order, work)
    if order.get("practice"):
        return view("Ding. %s Practice slips served: %d." % (order["thanks"], game.practice_count()), rang=True)
    words = "Slip %d is served." % order["number"] if first else "Served again."
    if first:
        words += " New in the Bake Book: %s." % " and ".join(b["name"] for b in bakebook.for_slip(order["number"]))
    return view("Ding. %s %s" % (order["thanks"], words), rang=True)


def hint():
    order = game.order
    if game.work_of(order)["done"]:
        return view("This order is already in the drawer.", ok=False)
    rung = game.rung_of(order)
    if rung >= hints.TOP_RUNG[difficulty]:
        return view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "That is every hint there is for this slip.", ok=False)
    rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
    game.open_rung(order, rung)
    return view(["Nudge opened.", "Hint opened: the bigger trays to turn on are marked.", "Answer opened."][rung - 1])


def set_answer():
    order = game.order
    work = game.touch(order)
    if work["done"] or min(game.rung_of(order), hints.TOP_RUNG[difficulty]) < hints.RUNGS:
        return view("Open the answer step first.", ok=False)
    answer = solver.nearest(order, work["switches"])
    moved = solver.flips(order, work["switches"], answer)
    work["switches"] = list(answer)
    work["flips"] += moved
    game.tally["flips"] += moved
    return view("The trays are set. Ring the bell when you like.")


def practice_start(code, trays):
    checked = practice.check_seed(code)
    if not checked["ok"]:
        return view(checked["message"], ok=False)
    if states.whole(trays) not in practice.TRAY_CHOICES:
        return view("The Practice Counter has 4, 6 or 8 trays.", ok=False)
    game.start_practice(checked["seed"], trays)
    return view("Practice counter, slip %d: %s." % (game.order["number"], views.title(game.order)))


def next_slip():
    if game.practising:
        game.next_practice()
        return view("Practice slip %d: %s." % (game.order["number"], views.title(game.order)))
    ids = [o["id"] for o in orders.ALL]
    at = ids.index(game.current)
    after = ids[at + 1:] + ids[:at + 1]
    waiting = [oid for oid in after if oid not in game.served]
    take(waiting[0] if waiting else after[0])
    return view("Slip %d: %s." % (game.order["number"], views.title(game.order)))


def set_difficulty(level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return view("That is not a difficulty.", ok=False)
    difficulty = level
    return view("")


def _dispatch(action, request):
    if action == "difficulty":
        return set_difficulty(request.get("level"))
    if action == "open":
        return view()
    if action == "reset":
        game.__init__()
        return view("A fresh bakery. Every slip is back on the spike.")
    if action == "slip":
        oid = request.get("id")
        if not isinstance(oid, str) or oid not in orders.BY_ID:
            return view("There is no such slip.", ok=False)
        take(oid)
        return view("Slip %d: %s." % (game.order["number"], views.title(game.order)))
    if action == "chapter":
        number = states.whole(request.get("number"), 1, len(orders.CHAPTERS))
        if number is None:
            return view("There is no such chapter.", ok=False)
        game.chapter = number - 1
        return view("%s." % orders.CHAPTERS[number - 1]["title"])
    if action == "flip":
        return flip(request.get("row"), request.get("i"))
    if action == "clear":
        game.clear()
        return view("The counter is clear. Take your time.")
    if action == "ring":
        return ring()
    if action == "hint":
        return hint()
    if action == "set_answer":
        return set_answer()
    if action == "practice_start":
        return practice_start(request.get("seed"), request.get("trays"))
    if action == "practice_stop":
        take(game.current)
        return view("Back to the order slips.")
    if action == "next":
        return next_slip()
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(action, request))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page: a no-op."""
    try:
        import js
        refresh = getattr(js.window, "binaryBakeryRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
