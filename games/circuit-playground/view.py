"""Circuit Playground -- the one reply the page draws from. The page never works anything out: every number and word comes from here."""

import parts
import readings
import render
import symbols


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
           "pos": part.pos, "ends": [_end(board, sol, part, t) for t in part.terminals()]}
    if part.kind == "ground":
        out.update(volts="0 V", amps="", power="")
    else:
        v, i = sol.drop[part.slot], sol.current[part.slot]
        out.update(volts=readings.volts(abs(v)), amps=readings.amps(i), power=readings.watts(v * i))
    if part.kind == "capacitor":
        out["charge"] = readings.volts(part.uv / 1000000.0)
    return out


def build(bench, sol, cols, message="", ok=True, can_undo=False):
    board = bench.board
    return {
        "ok": ok, "message": message, "cols": cols, "svg": render.board_svg(board, sol, cols),
        "cards": [card(board, sol, p) for p in board.sorted_parts()],
        "ends": [{"id": "%d%s" % (p.slot, t), "label": render.end_label(board, "%d%s" % (p.slot, t))}
                 for p in board.sorted_parts() for t in p.terminals()],
        "wires": len(board.wires), "used": len(board.parts), "slots": parts.SLOTS,
        "warnings": [w["text"] for w in readings.warnings(board, sol)],
        "no_ground": bool(board.of("battery")) and not board.of("ground"),
        "drawer": [{"kind": k, "name": parts.name(k), "icon": symbols.icon(k), "met": k in bench.met, "placeable": k != "wire"}
                   for k in parts.ORDER],
        "totals": {"met": len(bench.met), "of_parts": len(parts.ORDER), "built": len(bench.built)},
        "has_capacitor": bool(board.of("capacitor")), "can_undo": can_undo,
    }
