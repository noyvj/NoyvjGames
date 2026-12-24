"""Circuit Playground -- what the bench notices after every change: parts met, boards that carried a current, a lamp lit and the
"would burn out" story. Each one feeds a number on the page, so playing always counts toward something."""

import zlib

import discoveries
import jobs
import parts
import readings
import state


def signature(board):
    """A fingerprint of what is on the board: the parts, their values and the wires (not the switches or charges)."""
    text = ";".join("%d%s%s%d" % (p.slot, p.kind, p.value, p.flip) for p in board.sorted_parts())
    text += "|" + ",".join(sorted("%s-%s" % w for w in board.wires))
    return zlib.crc32(text.encode("utf-8"))


def observe(bench, sol):
    """Update what has been met, found and done; returns the sentences worth saying."""
    said = []
    board = bench.board
    on_board = {p.kind for p in board.parts.values()} | ({"wire"} if board.wires else set())
    said += ["New in the Parts Drawer: %s." % parts.name(k) for k in parts.ORDER if k in on_board - bench.met]
    bench.met |= on_board
    loads = board.of("lamp", "led", "buzzer", "resistor", "pot", "diode", "ammeter")
    flowing = any(abs(float(sol.current[p.slot])) >= readings.DARK_AMPS for p in loads)
    if flowing and board.of("battery"):
        mark = signature(board)
        if mark not in bench.built and len(bench.built) < state.MAX_SIGNATURES:
            bench.built.append(mark)
    if any(readings.level(p, sol) >= 1 for p in board.of("lamp")):
        bench.flags.add("lamp_lit")
    burning = any(w.get("burn") for w in readings.warnings(board, sol))
    if burning:
        bench.flags |= {"too_much_seen", "too_much_pending"}
    elif flowing and "too_much_pending" in bench.flags:
        bench.flags.discard("too_much_pending")
        bench.flags.add("too_much_fixed")
    new = discoveries.find(board, sol, bench.found)
    bench.found |= new
    said += ["Discovery: %s." % d[1] for d in discoveries.ALL if d[0] in new]
    job = jobs.BY_ID.get(bench.job)
    if job and job["id"] not in bench.jobs and jobs.passes(job, board, sol):
        bench.jobs.add(job["id"])
        said.append("Job done: %s." % job["name"])
    return said
