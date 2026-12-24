"""Circuit Playground -- the one reply the page draws from. The page never works anything out: every number and word comes from here."""

import achievements
import discoveries
import drawer
import goals
import hints
import info
import jobs
import parts
import readings
import render
import symbols
import wall


def _values(kind):
    allowed = parts.values(kind)
    if allowed is None:
        return []
    return [{"value": str(v), "text": parts.value_text(kind, v)} for v in allowed]


def _end(board, sol, part, t):
    name = "%d%s" % (part.slot, t)
    floating = name in sol.floating
    return {"id": name, "name": parts.terminal_name(part.kind, t), "volts": "not connected to a source" if floating else readings.volts(sol.volt[name]),
            "links": [{"id": o, "label": render.end_label(board, o)} for o in render.linked(board, name)]}


def card(board, sol, part):
    out = {"slot": part.slot, "kind": part.kind, "label": part.label(), "name": parts.name(part.kind), "word": readings.word(part, sol),
           "value": "" if parts.values(part.kind) is None else str(part.value), "values": _values(part.kind), "closed": part.closed,
           "about": drawer.CARDS[part.kind],
           "pos": part.pos, "ends": [_end(board, sol, part, t) for t in part.terminals()]}
    if part.kind == "ground":
        out.update(volts="0 V", amps="", power="")
    else:
        v, i = sol.drop[part.slot], sol.current[part.slot]
        out.update(volts=readings.volts(abs(v)), amps=readings.amps(i), power=readings.watts(v * i))
    if part.kind == "resistor":
        out["bands"] = parts.bands(part.value)
    if part.kind == "capacitor":
        out["charge"] = readings.volts(part.uv / 1000000.0)
    return out


def job_card(bench, sol, cols, top=hints.MAX_RUNG):
    job = jobs.BY_ID.get(bench.job)
    if job is None:
        return None
    set_name = next(name for _i, name, members in jobs.SETS if job in members)
    return {"id": job["id"], "name": job["name"], "set": set_name, "brief": job["brief"], "done": job["id"] in bench.jobs,
            "checks": [{"words": w, "met": m} for w, m in jobs.results(job, bench.board, sol)],
            "hint": hints.view(job, bench.hints.get(job["id"], 0), cols, top)}


def build(bench, sol, cols, message="", ok=True, can_undo=False, news=(), top=hints.MAX_RUNG):
    board = bench.board
    values = achievements.facts(bench)
    return {
        "achievements": achievements.view(values), "achievements_summary": achievements.summary(values),
        "ok": ok, "message": message, "cols": cols, "svg": render.board_svg(board, sol, cols, {w["slot"] for w in readings.warnings(board, sol)}),
        "cards": [card(board, sol, p) for p in board.sorted_parts()],
        "ends": [{"id": "%d%s" % (p.slot, t), "label": render.end_label(board, "%d%s" % (p.slot, t))}
                 for p in board.sorted_parts() for t in p.terminals()],
        "wires": len(board.wires), "used": len(board.parts), "slots": parts.SLOTS,
        "warnings": [w["text"] for w in readings.warnings(board, sol)],
        "no_ground": bool(board.of("battery")) and not board.of("ground"),
        "drawer": [{"kind": k, "name": parts.name(k), "icon": symbols.icon(k), "met": k in bench.met, "placeable": k != "wire"}
                   for k in parts.ORDER],
        "totals": {"met": len(bench.met), "of_parts": len(parts.ORDER), "built": len(bench.built), "jobs": len(bench.jobs),
                   "of_jobs": len(jobs.ALL), "found": len(bench.found), "of_found": len(discoveries.ALL)},
        "news": list(news), "job": job_card(bench, sol, cols, top), "job_sets": wall.job_sets(bench), "wall": wall.view(bench),
        "goals": goals.next_goals(bench), "info": info.view(),
        "has_capacitor": bool(board.of("capacitor")), "can_undo": can_undo,
    }
