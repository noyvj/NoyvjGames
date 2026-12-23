"""Robot Repair Shop -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                          the current view
  pick {robot}                  bring a robot to the bench (its shelf must be open)
  next                          the next open robot that is not fixed yet
  press {cmd, also?}            probe: press a command (a number) and see what moves; free and unlimited. With the Twin Probe tool, `also`
                                presses a second command at the same moment
  plug {bay, socket, port}      move a cable: the socket's cable goes into that port (the other cable takes its old port)
  part {bay, port, part}        fit a part from the bin into a port; part "" takes it out
  test                          the Test Rig: every command in order, Right or Wrong; all right means fixed
  restart                       put this robot's cables and parts back as it arrived and start a fresh attempt (a fix is never lost)
  visit {robot}                 let a visitor in at the door and take their gift
  hint                          open the next rung of the ladder (nudge, hint, answer); free
  apply_fix                     "Wire it for me": the right cables and parts (only once the answer rung is open; Hard has none)
  listen {port}                 the Stethoscope (a gift): hear which movement a port drives, once per robot and attempt
  difficulty {level}            easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  reset                         start the whole shop over
"""

import json

import achievements
import friends
import gifts
import hints
import robots
import rules
import state
import view

DIFFICULTIES = ("easy", "normal", "hard")
difficulty = "normal"                                           # told to the engine by the page and never saved
shop = state.Shop()
_transient = {"last": None, "test": None, "verdict": None}


def _forget():
    _transient.update(last=None, test=None, verdict=None)


def _view(message="", ok=True):
    return view.build(shop, message, ok, _transient, difficulty)


def _no(message):
    return _view(message, ok=False)


def _index(value, high):
    return state.whole(value, 0, high - 1)


def press(request):
    robot, attempt = shop.robot, shop.attempt
    cmd = _index(request.get("cmd"), robot.n)
    if cmd is None:
        return _no("That command does not exist.")
    commands = [cmd]
    if request.get("also") is not None:
        also = _index(request.get("also"), robot.n)
        if not friends.has_tool(shop, "twin"):
            return _no("You do not have the Twin Probe yet.")
        if also is None or also == cmd:
            return _no("The Twin Probe needs two different commands.")
        commands.append(also)
    rows, steps_list = [], []
    for c in commands:
        steps = robot.path(attempt.cables, attempt.parts, c)
        steps_list.append((c, steps))
        rows.append([[s["port"], s["part"] or ""] for s in steps])
    attempt.log = (attempt.log + [{"c": commands, "r": rows}])[-state.MAX_LOG:]
    attempt.probes += 1
    shop.tally["probes"] += 1
    poses = [[] for _ in robot.bays]
    lines = []
    right = True
    moved = False
    for c, steps in steps_list:
        for s in steps:
            if s["result"] is not None:
                poses[s["bay"]].append(s["result"])
                moved = True
        right = right and robot.command_right(attempt.cables, attempt.parts, c)
        lines.append("%s: %s" % (robot.words[c], rules.path_words(robot, steps)))
    if len(steps_list) > 1:
        moves = [rules.motion_words(*r) for pose in poses for r in pose]
        lines = ["%s and %s together: %s." % (robot.words[commands[0]], robot.words[commands[1]],
                                              "; ".join(moves) if moves else "nothing moves")]
    mood = "pleased" if right else ("puzzled" if moved else "dim")
    _transient.update(last={"poses": poses, "mood": mood, "lines": lines}, test=None, verdict=None)
    return _view(" ".join(lines))


def plug(request):
    robot, attempt = shop.robot, shop.attempt
    k = _index(request.get("bay"), len(robot.bays))
    socket, port = _index(request.get("socket"), robot.n), _index(request.get("port"), robot.n)
    if k is None or socket is None or port is None:
        return _no("That cable or port does not exist.")
    cables = attempt.cables[k]
    old = cables[socket]
    label = view.socket_labels(robot, k)[socket]
    if old == port:
        return _no("The %s cable is already in port %d." % (label, port + 1))
    other = cables.index(port)
    cables[socket], cables[other] = port, old
    attempt.rewires += 1
    shop.tally["rewires"] += 1
    _forget()
    return _view("%s now runs to port %d, and %s moves to port %d." % (label, port + 1, view.socket_labels(robot, k)[other], old + 1))


def fit(request):
    robot, attempt = shop.robot, shop.attempt
    k = _index(request.get("bay"), len(robot.bays))
    port = _index(request.get("port"), robot.n)
    part = request.get("part")
    if k is None or port is None or not isinstance(part, str) or not (part == "" or part in rules.PARTS):
        return _no("That part or port does not exist.")
    fitted = attempt.parts[k]
    if part == "":
        if port not in fitted:
            return _no("There is no part in port %d." % (port + 1))
        gone = fitted.pop(port)
        message = "You take the %s out of port %d and put it back in the bin." % (rules.PART_NAMES[gone], port + 1)
    else:
        have = robot.bin().get(part, 0)
        if not have:
            return _no("The bin holds no %s for this robot." % rules.PART_NAMES[part])
        if fitted.get(port) == part:
            return _no("Port %d already has the %s." % (port + 1, rules.PART_NAMES[part]))
        places = [(b, p) for b, bay in enumerate(attempt.parts) for p, x in sorted(bay.items()) if x == part]
        moved = ""
        if len(places) >= have:
            b, p = places[0]
            del attempt.parts[b][p]
            moved = " You move it out of port %d first." % (p + 1)
        fitted[port] = part
        message = "You fit the %s into port %d.%s" % (rules.PART_NAMES[part], port + 1, moved)
    attempt.rewires += 1
    shop.tally["rewires"] += 1
    _forget()
    return _view(message)


def _fixed_now(robot, attempt):
    """Called when the Test Rig passes; returns the verdict."""
    first = robot.id not in shop.fixed
    shop.fixed.add(robot.id)
    clean = attempt.fails == 0
    if clean:
        shop.clean.add(robot.id)
    tag = clean and not attempt.helped and attempt.probes <= robot.par
    if tag:
        shop.tags.add(robot.id)
    friends.on_repair(shop, robot.id)
    return {"kind": "fixed" if first else "tune", "first_run": clean, "tag": tag, "caption": robot.caption}


def test_rig(_request):
    robot, attempt = shop.robot, shop.attempt
    results = []
    for i, word in enumerate(robot.words):
        steps = robot.path(attempt.cables, attempt.parts, i)
        right = robot.command_right(attempt.cables, attempt.parts, i)
        results.append({"word": word, "wanted": view.wanted_text(robot, i), "got": view.got_text(robot, steps), "right": right})
    shop.tally["tests"] += 1
    good = sum(1 for r in results if r["right"])
    _transient.update(test=results, last=None)
    if good < robot.n:
        attempt.fails += 1
        _transient["verdict"] = {"kind": "wrong", "right": good, "of": robot.n}
        return _view("The Test Rig says %d of %d commands are Right. Nothing is lost: change the wiring and run it again." % (good, robot.n))
    verdict = _fixed_now(robot, attempt)
    verdict.update(right=good, of=robot.n)
    _transient["verdict"] = verdict
    words = "%s is fixed!" % robot.name if verdict["kind"] == "fixed" else "%s still works perfectly." % robot.name
    if verdict["tag"]:
        words += " A few-probes tag: you needed %d of %d." % (attempt.probes, robot.par)
    if shop.door:
        words += " Someone is at the door."
    return _view(words)


def restart(_request):
    robot, attempt = shop.robot, shop.attempt
    if attempt.pristine():
        return _no("This robot is already just as it arrived.")
    shop.attempts[robot.id] = state.Attempt(robot)
    shop.tally["restarts"] += 1
    _forget()
    return _view("%s is back as it arrived. A fix you made before is still yours." % robot.name)


def pick(request):
    rid = request.get("robot")
    if not isinstance(rid, str) or rid not in robots.BY_ID:
        return _no("There is no such robot.")
    if not robots.is_open(shop.fixed, rid):
        return _no("That shelf is not open yet: fix %d robots on the shelf before it." % robots.OPEN_AFTER)
    shop.current = rid
    _forget()
    return _view("%s rolls onto the bench." % robots.BY_ID[rid].name)


def next_one(_request):
    rid = robots.next_robot(shop.fixed, shop.current)
    if rid is None:
        return _no("There is no other open robot waiting.")
    return pick({"robot": rid})


def visit(request):
    rid = request.get("robot")
    if not isinstance(rid, str) or not friends.collect(shop, rid):
        return _no("Nobody by that name is at the door.")
    gift = gifts.gift_for(rid)
    _forget()
    return _view("%s comes in and gives you: %s. %s" % (robots.BY_ID[rid].name, gift["name"], gift["text"]))


def hint(_request):
    robot, attempt = shop.robot, shop.attempt
    if robot.is_fixed(attempt.cables, attempt.parts):
        return _no("This robot is wired correctly: there is nothing left to hint at.")
    new = hints.next_rung(min(attempt.rung, hints.rung_cap(difficulty)), difficulty)
    if new is None:
        if difficulty == "hard":
            return _no("Hard has no answer step: the nudge and the hint are every hint there is. Switch to Normal or Easy if you want it.")
        return _no("That is every hint there is for this robot.")
    attempt.rung = new
    if new >= 2:
        attempt.helped = True
    shop.tally["hints"] += 1
    words = {1: "Nudge opened.", 2: "Hint opened.", 3: "The answer is drawn faint on the patch bay and listed."}[new]
    return _view(words)


def apply_fix(_request):
    robot, attempt = shop.robot, shop.attempt
    if difficulty == "hard" or attempt.rung < 3:
        return _no("Hard has no answer step." if difficulty == "hard" else "The answer step is not open.")
    cables, parts = robot.fix()
    attempt.cables, attempt.parts = cables, parts
    attempt.helped = True
    attempt.rewires += 1
    shop.tally["rewires"] += 1
    _forget()
    return _view("The cables and parts are in place. Run the Test Rig.")


def listen(request):
    robot, attempt = shop.robot, shop.attempt
    port = _index(request.get("port"), robot.n)
    if not friends.has_tool(shop, "stethoscope"):
        return _no("You do not have the Stethoscope yet.")
    if port is None:
        return _no("That port does not exist.")
    if attempt.listened is not None:
        return _no("The Stethoscope has been used once on this robot. Take it apart again to use it once more.")
    attempt.listened = port
    attempt.helped = True
    shop.tally["hints"] += 1
    return _view(view.heard_text(shop))


def set_difficulty(request):
    global difficulty
    level = request.get("level")
    if level not in DIFFICULTIES:
        return _no("That is not a difficulty.")
    difficulty = level
    return _view()


def reset(_request):
    shop.__init__()
    _forget()
    return _view("The shop is swept and empty. Starting over.")


ACTIONS = {"open": lambda _r: _view(), "pick": pick, "next": next_one, "press": press, "plug": plug, "part": fit, "test": test_rig,
           "restart": restart, "visit": visit, "hint": hint, "apply_fix": apply_fix,
           "listen": listen, "difficulty": set_difficulty, "reset": reset}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    fn = ACTIONS.get(action) if isinstance(action, str) else None
    if fn is None:
        return json.dumps({"error": "unknown action " + repr(action)})
    return json.dumps(fn(request))


def get_state():
    data = shop.to_dict()
    earned = achievements.earned(achievements.facts(shop))
    if earned:
        data["achievements_earned"] = earned                     # written for the hub's dashboard, never read back (load() has no line for it)
    return data


def load_state(data):
    shop.load(data)
    _forget()
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "robotRepairShopRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
