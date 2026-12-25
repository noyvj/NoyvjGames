"""The Quiet Program -- the suggestion ladder, worked from where the Evening stands: a nudge, then this beat's lines, then the whole plan.

Every rung is read off the solver's fewest-lines plan, so a suggestion can never be one the rules would refuse."""

import net
import plan


def line_words(token, copies=1):
    """One advice line in plain words. `copies`: how many copies of its message are about (to say where it starts)."""
    kind, mid, src, dst, link = plan.parse(token)
    if kind == plan.REMEMBER:
        return "Remember this"
    if kind == plan.NUDGE:
        return "Nudge the %s line" % net.link_name(link)
    if kind == plan.COPY:
        return "Send two copies of %s from %s to %s" % (mid, net.name(src), net.name(dst))
    return "Send %s %sto %s" % (mid, "from %s " % net.name(src) if copies > 1 else "", net.name(dst))


def beat_words(lines):
    return "; ".join(line_words(t, 2) for t in lines) if lines else "send nothing (let the beat pass)"


def nudge(ev, state, route):
    first = route[0]
    moving = [plan.parse(t) for lines in route for t in lines if t[0] in "sc"]
    if "forgets" in ev.faults and not state[3] and first and first[0] == plan.REMEMBER:
        return "Wick will lose whatever you say first this beat. Think about what it must hold on to."
    if ev.ignored and any(link == ev.ignored for _k, _m, _s, _d, link in moving):
        return "The %s line is worth using, but Wick looks past it without a nudge." % net.link_name(ev.ignored)
    urgent = [(ev.by(m), m) for m, d in ev.wanted if (m, d) not in state[1] and ev.by(m) < ev.beats]
    if urgent:
        by, mid = min(urgent)
        return "Message %s is due by beat %d. Plan around it first." % (mid, by)
    if "shy" in ev.faults and not any(t[0] in "sc" for t in first):
        return "Letting this beat pass is not wasted: watch what Wick would do on its own."
    if moving:
        return "Look first at message %s and which road is shortest for it." % moving[0][1]
    return "Letting this beat pass is not wasted."


def rungs(ev, state, route, level):
    """The text of each open rung. `route` is the solver's remaining beats, or None."""
    out = {"rung": level, "nudge": "", "hint": "", "answer": "", "lines": [], "can_send": False}
    if not level or plan.finished(ev, state):
        return out
    if route is None:
        out["nudge"] = "From here nothing can deliver everything. Step back a beat or Restore; nothing is lost."
        return out
    if not route:
        return out
    out["nudge"] = nudge(ev, state, route)
    if level >= 2:
        out["hint"] = "This beat: %s." % beat_words(route[0])
        out["lines"] = list(route[0])
    if level >= 3:
        out["answer"] = " ".join("Beat %d: %s." % (state[2] + n, beat_words(lines)) for n, lines in enumerate(route))
        out["can_send"] = True
    return out
