"""Logic Gates -- the one entry point: handle(json) -> json, get_state(), load_state().

The page sends an action and draws what comes back; every rule lives in the modules this imports. Everything here is a pure function of
the wiring and the saved record: no randomness, no clock."""

import copy
import json

import achievements
import check
import info
import levels
import render
import state
import words
from net import parse_circuit, write_circuit
from sim import Sim

meta = state.new_meta()
history = []            # earlier boards of the open level, for Undo (not saved)
armed = None            # a source pin picked up, waiting for an input pin
target = None           # an input pin picked, waiting for a source
note = ""
last_result = None
probe = {"inputs": {}, "sim": None, "step": None, "prog": None}
difficulty = "normal"   # AN-17: easy | normal | hard, told to the engine by the page (a per-browser choice, never saved); Normal is the game as it was
timing_on = False
looking = None          # (chip type, board chip id or None) while a chip is being looked inside; never saved
placed = {}             # {level id: {chip id: (x, y)}} chips moved by hand on a phone; the page keeps them, never saved

SIXTEEN = ("FALSE", "A AND B", "A AND NOT B", "A", "NOT A AND B", "B", "A XOR B", "A OR B",
           "A NOR B", "A XNOR B", "NOT B", "A OR NOT B", "NOT A", "NOT A OR B", "A NAND B", "TRUE")


# ---- small helpers -------------------------------------------------------------------------------
def _cur():
    return state.level_view(meta["current"])


def _board():
    return meta["work"].setdefault(meta["current"], state.empty_circuit())


def _solved_ids():
    return [lid for lid, r in meta["levels"].items() if r["solved"]]


def _rec(level_id):
    return meta["levels"].setdefault(level_id, state.new_record())


def _allowed():
    return state.allowed_for(meta["current"], _solved_ids())


def _is_open(level_id):
    if level_id == state.SANDBOX:
        return True
    lv = levels.BY_ID.get(level_id)
    return lv is not None and (levels.is_open(lv, _solved_ids()) or meta["levels"].get(level_id, {}).get("solved", False))


def _first_open():
    for lv in levels.LEVELS:
        if not _rec(lv["id"]).get("solved") and levels.is_open(lv, _solved_ids()):
            return lv["id"]
    return levels.LEVELS[0]["id"]


def _fix_current():
    if meta["current"] != state.SANDBOX and not _is_open(meta["current"]):
        meta["current"] = _first_open()


def code_name(code):
    """The name of a two-input function's table code, or None for a table that depends on C."""
    if not achievements.is_two_input(code):
        return None
    idx = ((code >> 0) & 1) * 8 + ((code >> 2) & 1) * 4 + ((code >> 4) & 1) * 2 + ((code >> 6) & 1)
    return SIXTEEN[idx]


# ---- probe ---------------------------------------------------------------------------------------
def _prog():
    return check.build_prog(_cur(), _board())


def _run_script(upto):
    level = _cur()
    prog = probe["prog"]
    sim = Sim(prog)
    inputs = {n: 0 for n in level["ins"]}
    for step in level["steps"][:upto + 1]:
        inputs.update(step["set"])
        sim.step(inputs)
    probe["inputs"] = inputs
    probe["sim"] = sim


def _probe_rebuild():
    level = _cur()
    probe["prog"] = _prog()
    if probe["step"] is not None and level.get("steps"):
        probe["step"] = min(probe["step"], len(level["steps"]) - 1)
        _run_script(probe["step"])
    else:
        probe["step"] = None
        probe["sim"] = Sim(probe["prog"])
        probe["sim"].step(probe["inputs"])


def _value(src):
    sim = probe["sim"]
    if not src:
        return 0
    if src.startswith("in:"):
        return 1 if probe["inputs"].get(src[3:]) else 0
    if src.startswith("const:"):
        return int(src[6:])
    return sim.top_value(src) if sim else 0


# ---- evaluation ----------------------------------------------------------------------------------
def _evaluate():
    """Re-check the board, keep the record and the sandbox log current, and remember what to say."""
    global last_result, note
    level = _cur()
    _probe_rebuild()
    if meta["current"] == state.SANDBOX:
        last_result = None
        _sandbox_found()
        return
    result = check.check_level(level, _board())
    last_result = result
    rec = _rec(level["id"])
    count = len(_board()["chips"])
    if result["ok"]:
        first = not rec["solved"]
        rec["solved"] = True
        rec["chips"] = count if rec["chips"] is None else min(rec["chips"], count)
        if count <= level["par"] and not rec["answer"] and not rec["par"]:
            rec["par"] = True
            note = note or (f"Par: {count} chips." if not first else "")
        _tier_credit(level, rec, count)
        if first:
            gift = f" You keep the {levels.REGISTRY[level['unlock']]['label']} chip." if level["unlock"] else ""
            note = f"Level solved with {count} chips.{gift}" + (" That is par." if rec["par"] else "")


def _tier_credit(level, rec, count):
    """Easy and Hard keep their own record next to the Normal one. The Normal record above is always updated exactly as before (an
    objective result: fewest chips, reference par, no answer used), so a clear on any difficulty never lowers it."""
    if difficulty == "normal":
        return
    trec = meta["tiers"][difficulty].setdefault(level["id"], state.new_tier_record())
    trec["chips"] = count if trec["chips"] is None else min(trec["chips"], count)
    if count <= state.tier_par(level, difficulty) and not rec["answer"] and not trec["par"]:
        trec["par"] = True


def _par_flag(level_id, rec):
    """Whether a level shows as at par on the difficulty in use. Easy also shows a Normal par (it is the stricter result); Hard
    shows only what was earned on Hard."""
    if difficulty == "normal":
        return rec["par"]
    own = bool(meta["tiers"][difficulty].get(level_id, {}).get("par"))
    return own or (rec["par"] if difficulty == "easy" else False)


def _sandbox_found():
    global note
    level = _cur()
    circuit = _board()
    prog = probe["prog"]
    new = []
    for k, out in enumerate(level["outs"]):
        if not circuit["wires"].get("out:" + out):
            continue
        code, ok = 0, True
        if prog.is_simple:
            bits = check._input_bits(3)
            got = prog.truth_rows(dict(zip(level["ins"], bits)), 8)[out]
            code = got
        else:
            for r in range(8):
                sim = Sim(prog)
                if not sim.step(check.row_values(level["ins"], r)):
                    ok = False
                    break
                if sim.out(out):
                    code |= 1 << r
        if ok and code not in meta["found"]:
            meta["found"].append(code)
            meta["found"].sort()
            name = code_name(code)
            new.append(name if name else "a three-input table")
    if new:
        note = "New truth table: " + ", ".join(new) + "."


# ---- editing -------------------------------------------------------------------------------------
def _trim_history():
    while len(history) > state.undo_depth(difficulty):
        del history[0]


def _push_history():
    history.append(copy.deepcopy(_board()))
    _trim_history()


def _chip_by_id(cid):
    for c in _board()["chips"]:
        if c["id"] == cid:
            return c
    return None


def _a_add(req):
    ctype = req.get("type")
    level = _cur()
    if ctype not in _allowed():
        return "That chip is not on your shelf for this level."
    circuit = _board()
    if len(circuit["chips"]) >= level["cap"]:
        return f"The board is full ({level['cap']} chips). Remove one first."
    _push_history()
    cid = max([c["id"] for c in circuit["chips"]] + [0]) + 1
    circuit["chips"].append({"id": cid, "type": ctype})
    meta["stats"]["chips"] += 1
    return None


def _drop_wires_of(circuit, cid):
    prefix = f"{cid}."
    for dest in [d for d, s in circuit["wires"].items() if d.startswith(prefix) or s.startswith(prefix)]:
        del circuit["wires"][dest]


def _a_remove(req):
    circuit = _board()
    cid = req.get("id")
    if _chip_by_id(cid) is None:
        return "No such chip."
    _push_history()
    circuit["chips"] = [c for c in circuit["chips"] if c["id"] != cid]
    _drop_wires_of(circuit, cid)
    return None


def _a_paste(req):
    """Several chips at once, as one undo step (copy and paste, Duplicate). clip = {"chips": [{"id", "type"}], "wires": {dest: src}}
    with the copied chips' own ids. Wires between copied chips follow the copies; wires from a switch, a tie or a chip still on
    the board are kept; anything else is left off."""
    clip = req.get("clip")
    chips = clip.get("chips") if isinstance(clip, dict) else None
    if not isinstance(chips, list) or not chips:
        return "Nothing to paste."
    level, circuit = _cur(), _board()
    allowed = _allowed()
    if not all(isinstance(c, dict) and type(c.get("id")) is int and c.get("type") in allowed for c in chips):
        return "Some of those chips are not on your shelf for this level."
    if len(circuit["chips"]) + len(chips) > level["cap"]:
        return f"The board holds {level['cap']} chips, so {len(chips)} more will not fit."
    wires = clip.get("wires")
    wires = wires if isinstance(wires, dict) else {}
    snapshot = copy.deepcopy(circuit)
    top = max([c["id"] for c in circuit["chips"]] + [0])
    ids = {}
    for chip in chips:
        top += 1
        ids[str(chip["id"])] = top
        circuit["chips"].append({"id": top, "type": chip["type"]})
    added = 0
    for dest, src in sorted(wires.items()):
        old, _, pin = str(dest).partition(".")
        if old not in ids or not isinstance(src, str):
            continue
        source, _, out = src.partition(".")
        if not src.startswith(("in:", "const:")) and source in ids:
            src = f"{ids[source]}.{out}"
        dest = f"{ids[old]}.{pin}"
        if state.dest_ok(dest, circuit, level) and state.source_ok(src, circuit, level):
            circuit["wires"][dest] = src
            added += 1
            if not level["loops"] and state.has_loop(circuit, level):
                del circuit["wires"][dest]
                added -= 1
    history.append(snapshot)
    _trim_history()
    meta["stats"]["chips"] += len(chips)
    meta["stats"]["wires"] += added
    return None


def _a_remove_many(req):
    circuit = _board()
    ids = req.get("ids")
    gone = [cid for cid in ids if _chip_by_id(cid) is not None] if isinstance(ids, list) else []
    if not gone:
        return "No such chip."
    _push_history()
    circuit["chips"] = [c for c in circuit["chips"] if c["id"] not in gone]
    for cid in gone:
        _drop_wires_of(circuit, cid)
    return None


def _set_wire(dest, src):
    """Change one wire. Returns an error string or None."""
    level, circuit = _cur(), _board()
    if not state.dest_ok(dest, circuit, level):
        return "That pin does not exist."
    if src in (None, ""):
        if dest in circuit["wires"]:
            _push_history()
            del circuit["wires"][dest]
        return None
    if not state.source_ok(src, circuit, level):
        return "That source does not exist."
    if circuit["wires"].get(dest) == src:
        return None
    snapshot = copy.deepcopy(circuit)
    circuit["wires"][dest] = src
    if not level["loops"] and state.has_loop(circuit, level):
        meta["work"][meta["current"]] = snapshot
        return "That would loop the wire back on itself. Loops are for the memory boards and the sandbox."
    history.append(snapshot)
    _trim_history()
    meta["stats"]["wires"] += 1
    return None


def _a_wire(req):
    return _set_wire(req.get("dest"), req.get("src"))


def _a_pick(req):
    """A tap on a pin in the drawing. A source arms; an input pin takes the armed source (and stays armed for the next pin)."""
    global armed, target
    pin = req.get("pin")
    if not isinstance(pin, str) or pin[:2] not in ("s:", "d:"):
        return "Not a pin."
    ident = pin[2:]
    if pin[:2] == "s:":
        if target is not None:
            dest, target = target, None
            return _set_wire(dest, ident)
        armed = None if armed == ident else ident
        return None
    if armed is not None:
        return _set_wire(ident, armed)
    target = None if target == ident else ident
    return None


def _a_clear_pick(_req):
    global armed, target
    armed = target = None
    return None


def _a_undo(_req):
    if not history:
        return "Nothing to undo."
    meta["work"][meta["current"]] = history.pop()
    return None


def _a_clear(_req):
    circuit = _board()
    if not circuit["chips"] and not circuit["wires"]:
        return None
    meta["backup"][meta["current"]] = copy.deepcopy(circuit)
    history.clear()
    meta["work"][meta["current"]] = state.empty_circuit()
    return None


def _a_restore(_req):
    saved = meta["backup"].get(meta["current"])
    if not saved:
        return "Nothing to restore."
    history.append(copy.deepcopy(_board()))
    meta["work"][meta["current"]] = copy.deepcopy(saved)
    return None


def _a_start(req):
    global armed, target, looking
    lid = req.get("level")
    if lid != state.SANDBOX and lid not in levels.BY_ID:
        return "Unknown level."
    if not _is_open(lid):
        missing = levels.missing_chips(levels.BY_ID[lid], _solved_ids())
        return "This level is waiting for: " + ", ".join(levels.REGISTRY[c]["label"] for c in missing) + "."
    looking = None
    meta["current"] = lid
    history.clear()
    armed = target = None
    probe["inputs"] = {}
    probe["step"] = None
    return None


def _a_next(_req):
    nxt = _first_open()
    if _rec(nxt).get("solved"):
        return "Every level you can open is already solved."
    return _a_start({"level": nxt})


def _a_flip(req):
    name = req.get("name")
    level = _cur()
    if name not in level["ins"]:
        return "No such switch."
    if probe["step"] is not None:
        probe["step"] = None
    probe["inputs"][name] = 0 if probe["inputs"].get(name) else 1
    meta["stats"]["flips"] += 1
    probe["sim"].step(probe["inputs"])
    return "NOEVAL"


def _a_script(req):
    level = _cur()
    if level.get("kind") != "seq":
        return "This level has no script."
    k = req.get("step")
    if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < len(level["steps"]):
        return "No such step."
    probe["step"] = k
    _run_script(k)
    return "NOEVAL"


def _a_manual(_req):
    probe["step"] = None
    probe["inputs"] = {}
    probe["sim"] = Sim(probe["prog"])
    probe["sim"].step(probe["inputs"])
    return "NOEVAL"


def _a_resume(req):
    """Put the switches (or the script step) back as the last visit left them. Not a flip: no counter moves."""
    level = _cur()
    step = req.get("step")
    if level.get("kind") == "seq" and isinstance(step, int) and not isinstance(step, bool) and 0 <= step < len(level["steps"]):
        probe["step"] = step
        _run_script(step)
        return "NOEVAL"
    inputs = req.get("inputs")
    if not isinstance(inputs, dict):
        return "NOEVAL"
    probe["step"] = None
    probe["inputs"] = {n: 1 for n in level["ins"] if inputs.get(n) == 1}
    probe["sim"] = Sim(probe["prog"])
    probe["sim"].step(probe["inputs"])
    return "NOEVAL"


def _a_hint(_req):
    level = _cur()
    if meta["current"] == state.SANDBOX:
        return "The sandbox has no hints."
    rec = _rec(level["id"])
    if rec["hints"] >= _max_rung():
        return "That is every hint there is."
    rec["hints"] += 1
    if difficulty == "easy" and rec["hints"] == 1:
        rec["hints"] = 2          # Easy: the first press opens the nudge and the hint together
    return "NOEVAL"


def _max_rung():
    return state.MAX_HINT - 1 if difficulty == "hard" else state.MAX_HINT


def _answer_ready(rec):
    """Hard has no answer step. Easy needs the nudge and the hint open; Normal needs all three rungs, as ever."""
    if difficulty == "hard":
        return False
    return rec["hints"] >= (2 if difficulty == "easy" else state.MAX_HINT)


def _a_place_answer(_req):
    level = _cur()
    if meta["current"] == state.SANDBOX:
        return "The sandbox has no answer."
    if difficulty == "hard":
        return "Hard has no answer step. Switch to Normal or Easy in the Difficulty panel if you want it."
    rec = _rec(level["id"])
    if not _answer_ready(rec):
        return "Ask for the hints first."
    _push_history()
    rec["answer"] = True
    meta["work"][level["id"]] = copy.deepcopy(level["ref"])
    meta["stats"]["chips"] += len(level["ref"]["chips"])
    meta["stats"]["wires"] += len(level["ref"]["wires"])
    return None


def _a_place(req):
    """The page's whole chip layout (display only): anything that is not a whole number on the board is dropped."""
    def whole(v):
        return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 4000

    placed.clear()
    layout = req.get("layout")
    for lid, spots in layout.items() if isinstance(layout, dict) else []:
        if not isinstance(spots, dict):
            continue
        clean = {int(cid): (xy[0], xy[1]) for cid, xy in spots.items()
                 if cid.isdigit() and isinstance(xy, list) and len(xy) == 2 and whole(xy[0]) and whole(xy[1])}
        if clean:
            placed[lid] = clean
    return "NOEVAL"


def _a_difficulty(req):
    global difficulty
    level = req.get("level")
    if level not in state.DIFFICULTIES:
        return "That is not a difficulty."
    difficulty = level
    _trim_history()
    return "NOEVAL"


def _a_timing(req):
    global timing_on
    timing_on = req.get("on") is True
    return "NOEVAL"


def _a_inside(req):
    """Open a built chip up (the Desktop page's window). `id` is a chip on the board (shown with the inputs it has now), `type`
    a chip on your shelf (all inputs 0); neither closes it. Nothing about the board or the save changes."""
    global looking
    cid, ctype = req.get("id"), req.get("type")
    if cid is None and ctype is None:
        looking = None
        return "NOEVAL"
    if cid is not None:
        chip = _chip_by_id(cid)
        ctype = chip["type"] if chip else None
    elif ctype not in levels.unlocked(_solved_ids()):
        ctype = None
    if ctype not in levels.REGISTRY or levels.REGISTRY[ctype]["kind"] != "net":
        return "Only a chip you built has a circuit inside."
    looking = (ctype, cid)
    return "NOEVAL"


def _a_load_circuit(req):
    """A circuit text file (net.py's form) onto the sandbox board, replacing what is there (Undo and Restore bring it back).
    Lines starting with # are notes. Every chip must be one you have earned."""
    text = req.get("text")
    if not isinstance(text, str) or len(text) > 8000:
        return "That is not a circuit file."
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    have = levels.unlocked(_solved_ids())
    try:
        circuit = parse_circuit(text, state.SANDBOX_INS, state.SANDBOX_OUTS, levels.REGISTRY)
    except (ValueError, KeyError, IndexError):
        return "That file could not be read as a circuit (lines like  p = and(A, B)  and  X := p)."
    if not circuit["chips"] and not circuit["wires"]:
        return "That file has no circuit in it."
    locked = sorted({levels.REGISTRY[c["type"]]["label"] if c["type"] in levels.REGISTRY else c["type"]
                     for c in circuit["chips"] if c["type"] not in have})
    if locked:
        return "It needs chips you have not earned yet: " + ", ".join(locked) + "."
    if len(circuit["chips"]) > state.SANDBOX_CAP:
        return f"It has more than the sandbox's {state.SANDBOX_CAP} chips."
    _a_start({"level": state.SANDBOX})
    before = copy.deepcopy(_board())
    history.append(before)
    if before["chips"] or before["wires"]:
        meta["backup"][state.SANDBOX] = before
    meta["work"][state.SANDBOX] = circuit
    meta["stats"]["chips"] += len(circuit["chips"])
    meta["stats"]["wires"] += len(circuit["wires"])
    return None


ACTIONS = {"load_circuit": _a_load_circuit, "inside": _a_inside, "paste": _a_paste, "remove_many": _a_remove_many, "place": _a_place, "resume": _a_resume, "add": _a_add, "remove": _a_remove, "wire": _a_wire, "pick": _a_pick, "cancel": _a_clear_pick, "undo": _a_undo,
           "clear": _a_clear, "restore": _a_restore, "start": _a_start, "next": _a_next, "flip": _a_flip, "script": _a_script,
           "manual": _a_manual, "hint": _a_hint, "answer": _a_place_answer, "difficulty": _a_difficulty, "timing": _a_timing}
READ_ONLY = ("open", "reset")


# ---- the view ------------------------------------------------------------------------------------
def _options(circuit, level, dest):
    """Every source a pin could take, as {value, label}."""
    opts = [{"value": "", "label": "nothing (floats at 0)"}]
    opts += [{"value": "in:" + n, "label": "Switch " + n} for n in level["ins"]]
    opts += [{"value": "const:0", "label": "Tied to 0"}, {"value": "const:1", "label": "Tied to 1"}]
    banned = set()
    if not level["loops"]:
        banned = _descendants(circuit, dest)
    for chip in circuit["chips"]:
        if chip["id"] in banned:
            continue
        d = levels.REGISTRY[chip["type"]]
        for pin in d["outs"]:
            label = f"Chip {chip['id']} ({d['label']})" + (f" output {pin}" if len(d["outs"]) > 1 else "")
            opts.append({"value": f"{chip['id']}.{pin}", "label": label})
    return opts


def _descendants(circuit, dest):
    """Chip ids that cannot feed `dest` without a loop: the chip itself and everything it feeds."""
    if dest.startswith("out:"):
        return set()
    start = int(dest.split(".")[0])
    feeds = {}
    for d, s in circuit["wires"].items():
        if d.startswith("out:") or s.startswith(("in:", "const:")):
            continue
        feeds.setdefault(int(s.split(".")[0]), set()).add(int(d.split(".")[0]))
    seen, stack = {start}, [start]
    while stack:
        for nxt in feeds.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def _board_view():
    level, circuit = _cur(), _board()
    chips = []
    for chip in circuit["chips"]:
        d = levels.REGISTRY[chip["type"]]
        pins = []
        for pin in d["ins"]:
            dest = f"{chip['id']}.{pin}"
            src = circuit["wires"].get(dest)
            pins.append({"pin": pin, "dest": dest, "src": src or "", "text": words.src_label(src, circuit), "options": _options(circuit, level, dest)})
        chips.append({"id": chip["id"], "type": chip["type"], "label": d["label"], "blurb": d["blurb"], "ins": pins, "outs": list(d["outs"])})
    lamps = []
    for name in level["outs"]:
        dest = "out:" + name
        src = circuit["wires"].get(dest)
        lamps.append({"name": name, "dest": dest, "src": src or "", "text": words.src_label(src, circuit), "value": _value(src) if src else 0,
                      "options": _options(circuit, level, dest)})
    return {"chips": chips, "lamps": lamps, "count": len(circuit["chips"]), "cap": level["cap"], "wires": len(circuit["wires"])}


def _picker():
    solved = _solved_ids()
    out = []
    for ch in levels.CHAPTERS:
        items = []
        for lv in levels.LEVELS:
            if lv["chapter"] != ch["id"]:
                continue
            rec = meta["levels"].get(lv["id"], state.new_record())
            miss = [levels.REGISTRY[c]["label"] for c in levels.missing_chips(lv, solved)]
            items.append({"id": lv["id"], "name": lv["name"], "index": lv["index"], "solved": rec["solved"], "par": _par_flag(lv["id"], rec),
                          "open": not miss or rec["solved"], "missing": miss, "current": lv["id"] == meta["current"],
                          "unlock": levels.REGISTRY[lv["unlock"]]["label"] if lv["unlock"] else None})
        out.append({"id": ch["id"], "name": ch["name"], "intro": ch["intro"], "levels": items,
                    "cleared": sum(1 for i in items if i["solved"]), "total": len(items)})
    return out


def _shelf():
    have = set(levels.unlocked(_solved_ids()))
    return [{"type": c, "label": levels.REGISTRY[c]["label"], "blurb": levels.REGISTRY[c]["blurb"], "ins": levels.REGISTRY[c]["ins"],
             "outs": levels.REGISTRY[c]["outs"], "unlocked": c in have} for c in levels.CHIP_ORDER]


def _table(level):
    result = last_result
    if level.get("kind") == "free":
        return None
    out = {"ins": level["ins"], "outs": level["outs"], "kind": level["kind"], "ok": result["ok"], "right": result["right"], "total": result["total"],
           "message": result["message"], "rows": result["rows"], "settled": result["settled"]}
    return out


MAX_HOVER_INS = 4   # the wire hover card lists rows only for small tables (16 rows at most)


def _rows_high(level, circuit):
    """{source: [row labels where that wire is 1]} for the hover card on a wire, or None where a table makes no sense (a script level,
    a big table, or no program yet). A row label is the input bits in the level's input order, e.g. "01"."""
    ins = level["ins"]
    prog = probe["prog"]
    if prog is None or level.get("steps") or len(ins) > MAX_HOVER_INS:
        return None
    srcs = set(circuit["wires"].values())
    out = {s: [] for s in srcs}
    for r in range(1 << len(ins)):
        values = check.row_values(ins, r)
        sim = Sim(prog)
        sim.step(values)
        label = "".join(str(values[n]) for n in ins)
        for s in srcs:
            if s.startswith("in:"):
                on = values.get(s[3:], 0)
            elif s.startswith("const:"):
                on = int(s[6:])
            else:
                on = sim.top_value(s)
            if on:
                out[s].append(label)
    return out


def _timing():
    if not timing_on:
        return None
    level = _cur()
    if not level.get("steps"):
        return None
    circuit = _board()
    sim = Sim(probe["prog"])
    inputs = {n: 0 for n in level["ins"]}
    switch_bits = {n: [] for n in level["ins"]}
    lamp_bits = {n: [] for n in level["outs"]}
    pins = [(f"{c['id']}.{pin}", f"{levels.REGISTRY[c['type']]['label']} #{c['id']} {pin}")
            for c in circuit["chips"] for pin in levels.REGISTRY[c["type"]]["outs"]]
    pin_bits = {src: [] for src, _name in pins}
    for step in level["steps"]:
        inputs.update(step["set"])
        sim.step(inputs)
        for src in pin_bits:
            pin_bits[src].append(sim.top_value(src))
        for name in level["ins"]:
            switch_bits[name].append(1 if inputs.get(name) else 0)
        for name in level["outs"]:
            src = circuit["wires"].get("out:" + name)
            val = 0
            if src:
                if src.startswith("const:"):
                    val = int(src[6:])
                elif src.startswith("in:"):
                    val = inputs.get(src[3:], 0)
                else:
                    val = sim.top_value(src)
            lamp_bits[name].append(val)
    rows = []
    for name in level["ins"]:
        rows.append({"name": name, "kind": "switch", "bits": switch_bits[name]})
    for name in level["outs"]:
        rows.append({"name": name, "kind": "lamp", "bits": lamp_bits[name]})
    wires = [{"name": name, "kind": "chip", "bits": pin_bits[src]} for src, name in pins]
    return {"steps": len(level["steps"]), "rows": rows, "wires": wires}


def _inside():
    """The circuit inside the chip being looked at, drawn like a board. Its values are a fresh copy's, on the chip's inputs."""
    if looking is None:
        return None
    ctype, cid = looking
    d = levels.REGISTRY[ctype]
    if cid is not None:
        chip = _chip_by_id(cid)
        if chip is None or chip["type"] != ctype:
            return None
    wires = _board()["wires"]
    inputs = {pin: _value(wires.get(f"{cid}.{pin}")) if cid is not None else 0 for pin in d["ins"]}
    level = {"ins": d["ins"], "outs": d["outs"]}
    sim = Sim(check.build_prog(level, d["net"]))
    sim.step(inputs)

    def value(src):
        if src.startswith("in:"):
            return inputs.get(src[3:], 0)
        return int(src[6:]) if src.startswith("const:") else sim.top_value(src)

    svg, width = render.draw(level, d["net"], value, inputs)
    return {"type": ctype, "id": cid, "label": d["label"], "svg": svg, "width": width, "text": words.describe(d["net"], d["outs"]),
            "inputs": [{"pin": pin, "value": inputs[pin]} for pin in d["ins"]]}


def view():
    level = _cur()
    circuit = _board()
    if probe["prog"] is None:
        _probe_rebuild()
    svg, width = render.draw(level, circuit, _value, probe["inputs"], armed, target, _rows_high(level, circuit),
                             placed.get(meta["current"]))
    recs = meta["levels"]
    solved = sum(1 for r in recs.values() if r["solved"])
    sandbox = meta["current"] == state.SANDBOX
    rec = recs.get(level["id"], state.new_record())
    v = {
        "note": note, "svg": svg, "svg_width": width, "armed": armed, "target": target,
        "stats": {"solved": solved, "total": len(levels.LEVELS), "par": sum(1 for lid, r in recs.items() if _par_flag(lid, r)), "chips": meta["stats"]["chips"],
                  "wires": meta["stats"]["wires"], "flips": meta["stats"]["flips"], "found": len(meta["found"]),
                  "sixteen": achievements.sixteen_found(meta["found"])},
        "goals": achievements.goals(meta), "achievements": achievements.view(meta),
        "picker": _picker(), "shelf": _shelf(),
        "board": _board_view(), "text": words.describe(circuit, level["outs"]),
        "palette": [{"type": c, "label": levels.REGISTRY[c]["label"], "blurb": levels.REGISTRY[c]["blurb"], "built": levels.REGISTRY[c]["kind"] == "net"}
                    for c in _allowed()],
        "probe": {"inputs": {n: 1 if probe["inputs"].get(n) else 0 for n in level["ins"]}, "step": probe["step"],
                  "settled": probe["sim"].settled if probe["sim"] else True},
        "can_undo": bool(history), "can_restore": bool(meta["backup"].get(meta["current"])),
        "level": {"id": level["id"], "name": level["name"], "ins": level["ins"], "outs": level["outs"], "cap": level["cap"], "loops": level["loops"],
                  "sandbox": sandbox, "kind": level.get("kind", "free")},
        "table": _table(level) if not sandbox else None,
        "sandbox": {"found": len(meta["found"]), "total": 256,
                    "sixteen": [{"name": n, "found": any(code_name(c) == n for c in meta["found"])} for n in SIXTEEN]},
        "info": info.view(), "timing": _timing(), "inside": _inside(), "circuit_text": write_circuit(circuit, levels.REGISTRY), "difficulty": difficulty,
        "story": [{"name": lv["name"], "text": lv["log"]} for lv in levels.LEVELS if recs.get(lv["id"], {}).get("solved")],
    }
    if sandbox:
        v["level"].update({"goal": "A free board: switches A, B and C, lamps X and Y, every chip you have earned, loops allowed. Every new truth table a lamp makes is logged.",
                           "chapter": 0, "index": 0, "par": None, "chapter_name": "Sandbox", "intro": "", "log": "", "unlock": None})
        v["hints"] = None
    else:
        ch = levels.CHAPTERS[level["chapter"] - 1]
        v["level"].update({"goal": level["goal"], "chapter": level["chapter"], "chapter_name": ch["name"], "index": level["index"], "par": level["par"],
                           "intro": ch["intro"] if level["index"] == next(lv["index"] for lv in levels.LEVELS if lv["chapter"] == level["chapter"]) else "",
                           "log": level["log"], "unlock": levels.REGISTRY[level["unlock"]]["label"] if level["unlock"] else None,
                           "steps": len(level["steps"]) if level["steps"] else 0,
                           "record": rec if difficulty == "normal" else dict(rec, par=_par_flag(level["id"], rec))})
        rung = min(rec["hints"], _max_rung())
        v["hints"] = {"rung": rung, "nudge": level["nudge"] if rung >= 1 else None,
                      "hint": level["hint"] if rung >= 2 else None,
                      "answer": words.describe(level["ref"], level["outs"]) if rung >= 3 else None,
                      "answer_used": rec["answer"], "max": _max_rung(), "answer_ready": _answer_ready(rec)}
    return v


def handle(request_json):
    global note
    note = ""
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    if action == "reset":
        _reset()
    elif action in ACTIONS:
        error = ACTIONS[action](request)
        if error and error != "NOEVAL":
            note = error
        elif error is None:
            _fix_current()
            _evaluate()
    elif action is not None and action != "open":
        return json.dumps({"error": "unknown action"})
    if action in (None, "open", "reset") or probe["prog"] is None:
        _fix_current()
        _evaluate()
    return json.dumps(view())


def _reset():
    global meta, armed, target, last_result, looking
    meta = state.new_meta()
    history.clear()
    armed = target = looking = None
    last_result = None
    probe.update({"inputs": {}, "sim": None, "step": None, "prog": None})


def get_state():
    data = {"schema": state.SCHEMA}
    m = state.meta_to_dict(meta)
    if m:
        data["meta"] = m
    earned = achievements.earned(meta)
    if earned:
        data["achievements_earned"] = earned       # a write-only projection for the hub dashboard, never read back
    return data


def load_state(data):
    """Merge a saved state in: records keep the better of each, counters keep the larger, found tables union; boards come from the save."""
    global meta, armed, target
    try:
        incoming = state.clean_meta((data or {}).get("meta"))
        meta = state.merge_meta(meta, incoming)
        history.clear()
        armed = target = None
        probe.update({"inputs": {}, "sim": None, "step": None, "prog": None})
        _fix_current()
        _evaluate()
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError):
        pass
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). A no-op under plain CPython."""
    try:
        import js
        refresh = getattr(js.window, "logicGatesRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
