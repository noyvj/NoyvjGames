"""Space Museum -- the suggestion ladder for one brief or arrangement: a nudge (what it looks at), a hint (two objects you hold that help), then a whole
answer shown as ghosts with a button to set it up. Only when asked; it costs nothing and takes nothing away."""

import briefs
import layout
import rooms
import solver

ABOUT = {"theme": "theme (the word under each object)", "source": "source (the crate or game each object came from)",
         "size": "size (small, medium or large)", "era": "era (Dawn, Noon or Dusk, on each object's card)"}
TOP = 3


def target(state):
    """The first unmet job in the room you are in, or None."""
    for kind in rooms.KINDS:
        job_id = "%s.%s" % (state.room, kind)
        if job_id not in state.done:
            return job_id
    return None


def pool(state, cat):
    """Held objects, the ones to prefer first: already in this room, then in the tray, then on display elsewhere."""
    here = set(state.layout.get(state.room, {}).values())
    elsewhere = {o for r, slots in state.layout.items() if r != state.room for o in slots.values()}
    held = [cat.get(i) for i in state.held_ids()]
    return sorted([o for o in held if o], key=lambda o: (0 if o["id"] in here else 2 if o["id"] in elsewhere else 1, o["game"] != ""))


def answer(state, cat, job_id):
    """A list of object ids (None = leave empty), one for each slot of the job's room, or None."""
    _id, room, _kind, _text, clauses, _note = rooms.JOBS[job_id]
    return solver.solve(room["slots"], clauses, pool(state, cat))


def nudge(job_id):
    clauses = rooms.JOBS[job_id][4]
    used = sorted(briefs.attributes(clauses))
    if not used:
        return "This one is only about which places are filled."
    return "This one looks at %s." % " and ".join(ABOUT[a] for a in used)


def helpers(state, cat, job_id):
    """Ids of tray objects that would move an unmet part of this job forward (used on Easy)."""
    _id, room, _kind, _text, clauses, _note = rooms.JOBS[job_id]
    placed = layout.placed(state.layout, room["id"], cat)
    held = state.layout.get(room["id"], {})
    free = {k for n, k in enumerate(room["slots"]) if str(n + 1) not in held}
    if not free:
        return set()
    before = solver._score(clauses, placed)
    shown = {o for slots in state.layout.values() for o in slots.values()}
    out = set()
    for oid in state.held_ids():
        obj = cat.get(oid)
        if obj and oid not in shown and any(solver._score(clauses, placed + [(k, obj)]) > before for k in free):
            out.add(oid)
    return out


def view(state, cat):
    """What the suggestion box shows for the room you are in, and the ghost objects to draw."""
    job_id = target(state)
    blank = {"job": "", "title": "", "text": "", "rung": 0, "nudge": "", "hint": "", "answer": []}
    if job_id is None:
        return dict(blank, title="All three are done in this room."), {}
    _id, room, kind, text, _clauses, _note = rooms.JOBS[job_id]
    rung = state.rungs.get(job_id, 0)
    out = dict(blank, job=job_id, title="%s: %s" % (room["name"], rooms.KIND_NAMES[kind].lower()), text=text, rung=rung)
    ghost = {}
    if rung >= 1:
        out["nudge"] = nudge(job_id)
    if rung >= 2:
        found = answer(state, cat, job_id)
        if found is None:
            out["hint"] = "No layout can be made from your collection yet."
        else:
            here = state.layout.get(room["id"], {})
            fresh = [o for n, o in enumerate(found) if o and here.get(str(n + 1)) != o]
            names = [cat.get(o)["name"] for o in (fresh or [o for o in found if o])[:2]]
            out["hint"] = "Try %s." % " and ".join(names)
            if rung >= 3:
                slot_names = rooms.slot_names(room)
                out["answer"] = ["%s: %s" % (slot_names[n], cat.get(o)["name"] if o else "leave empty") for n, o in enumerate(found)]
                ghost = {n: cat.get(o) for n, o in enumerate(found) if o}
    return out, ghost

