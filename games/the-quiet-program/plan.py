"""The Quiet Program -- the rules. A pure function of the net, the posted faults and the advice: no clock, no luck, nothing hidden.

An Evening is played in beats. In one beat you give Wick a few advice lines (tokens):
    "s:A:sd>pl"   send message A from Sedge to Pollard            (1 line)
    "c:A:sd>pl"   send two copies: one stays, one crosses         (2 lines; only for a message with two addresses, once)
    "r"           "Remember this" (only with the forgetting fault) (1 line)
    "n:sd-pl"     nudge the line Wick looks past                  (1 line)
Each line carries one message a beat, a message crosses at most one line a beat, flickering lines work on odd beats only and broken lines never."""

import net

SEND, COPY, REMEMBER, NUDGE = "s", "c", "r", "n"


class Evening:
    def __init__(self, data):
        self.data = data
        self.id = data["id"]
        self.links = {net.link_id(a, b): kind for a, b, kind in data["links"]}
        self.order = [net.link_id(a, b) for a, b, _k in data["links"]]
        self.nodes = sorted({n for link in self.order for n in link.split("-")}, key=net.ORDER.index)
        self.msgs = {m["id"]: m for m in data["msgs"]}
        self.ids = tuple(self.msgs)
        self.faults = tuple(data.get("faults", ()))
        self.ignored = data.get("ignored")
        self.hold = data["hold"]
        self.beats = data["beats"]
        self.wanted = tuple((m["id"], d) for m in data["msgs"] for d in m["to"])
        self.near = {n: [] for n in self.nodes}
        for link in self.order:
            a, b = link.split("-")
            if self.links[link] != "down":
                self.near[a].append((b, link))
                self.near[b].append((a, link))
        self._dist = {}

    def by(self, mid):
        """The last beat by which message `mid` must arrive."""
        return self.msgs[mid].get("by") or self.beats

    def distance(self, a, b):
        """Fewest hops from a to b over lines that are not broken (99 if there is no way)."""
        if b not in self._dist:
            seen, edge = {b: 0}, [b]
            while edge:
                nxt = []
                for n in edge:
                    for other, _link in self.near[n]:
                        if other not in seen:
                            seen[other] = seen[n] + 1
                            nxt.append(other)
                edge = nxt
            self._dist[b] = seen
        return self._dist[b].get(a, 99)

    def works(self, link, beat):
        kind = self.links.get(link)
        return kind == "open" or (kind == "flaky" and beat % 2 == 1)


def start(ev):
    """(places of each message's copies, addresses reached, the next beat, Wick protected, lines lost to repeating)."""
    places = tuple((ev.msgs[m]["from"],) for m in ev.ids)
    return (places, frozenset(), 1, False, 0)


def cost(token):
    return 2 if token.startswith("c:") else 1


def capacity(ev, state):
    return max(0, ev.hold - state[4])


def parse(token):
    """(kind, message, from, to, link) or None."""
    if token == REMEMBER:
        return (REMEMBER, None, None, None, None)
    if not isinstance(token, str):
        return None
    parts = token.split(":")
    if len(parts) == 2 and parts[0] == NUDGE:
        ends = parts[1].split("-")
        if len(ends) == 2 and all(e in net.NODES for e in ends) and net.link_id(*ends) == parts[1]:
            return (NUDGE, None, None, None, parts[1])
        return None
    if len(parts) == 3 and parts[0] in (SEND, COPY):
        ends = parts[2].split(">")
        if len(ends) == 2 and all(e in net.NODES for e in ends) and ends[0] != ends[1]:
            return (parts[0], parts[1], ends[0], ends[1], net.link_id(*ends))
    return None


def refusal(ev, state, lines, token):
    """Why `token` cannot join the lines already given this beat, or "" if it can."""
    line = parse(token)
    if line is None:
        return "Wick does not know that line."
    if finished(ev, state):
        return "The Evening is over. Restore it to play it again."
    if sum(cost(t) for t in lines) + cost(token) > capacity(ev, state):
        room = capacity(ev, state)
        if not room:
            return "Wick is still repeating itself: no new line fits this beat. Send the beat as it is."
        return "Wick can hold only %d line%s this beat." % (room, "" if room == 1 else "s")
    kind, mid, src, dst, link = line
    beat = state[2]
    if kind == REMEMBER:
        if "forgets" not in ev.faults:
            return "Wick is not forgetting anything tonight."
        return "You have said it already." if token in lines else ""
    if kind == NUDGE:
        if "ignores" not in ev.faults or link != ev.ignored:
            return "That line does not need a nudge."
        return "You have nudged it already." if token in lines else ""
    if mid not in ev.msgs or link not in ev.links:
        return "There is no such line here."
    if ev.links[link] == "down":
        return "The %s line is broken." % net.link_name(link)
    if not ev.works(link, beat):
        return "The %s line is dark on even beats." % net.link_name(link)
    places = state[0][ev.ids.index(mid)]
    free = list(places)
    copies = len(places)
    for other in lines:
        kind2, mid2, src2, _dst2, link2 = parse(other)
        if kind2 in (SEND, COPY):
            if link2 == link:
                return "The %s line already carries a message this beat." % net.link_name(link)
            if mid2 == mid:
                if src2 in free:
                    free.remove(src2)
                copies += kind2 == COPY
    if src not in free:
        return "Message %s is not there to send." % mid
    if kind == COPY:
        if len(ev.msgs[mid]["to"]) < 2:
            return "Message %s has one address; one copy is enough." % mid
        if copies >= 2:
            return "There are two copies of %s already." % mid
    return ""


def finished(ev, state):
    """No address still open can be reached in time, or all are reached."""
    _places, got, beat, _mem, _echo = state
    return not any(beat <= ev.by(m) for m, d in ev.wanted if (m, d) not in got)


def grade(ev, state):
    n = len(state[1])
    return "delivered" if n == len(ev.wanted) else "mostly" if n else "quiet"


def play(ev, state, lines):
    """Wick carries out one beat: (new state, what happened). `lines` must each have passed `refusal`."""
    places, got, beat, mem, _echo = state
    events = []
    lines = list(lines)
    if "forgets" in ev.faults and not mem and lines and lines[0] != REMEMBER:
        events.append({"type": "lost", "line": lines.pop(0)})
    held = bool(lines) and lines[0] == REMEMBER
    now = {m: list(p) for m, p in zip(ev.ids, places)}
    nudged, flickers, arriving = set(), 0, []
    for token in lines:
        kind, mid, src, dst, link = parse(token)
        if kind == NUDGE:
            nudged.add(link)
        elif kind in (SEND, COPY):
            if "ignores" in ev.faults and link == ev.ignored and link not in nudged:
                events.append({"type": "ignored", "line": token})
                continue
            if src not in now[mid]:
                continue
            if kind == SEND:
                now[mid].remove(src)
            arriving.append((mid, dst))
            flickers += ev.links[link] == "flaky"
            events.append({"type": "move", "msg": mid, "from": src, "to": dst, "copy": kind == COPY})
    if not arriving and "shy" in ev.faults:
        wander = _wander(ev, state)
        if wander:
            mid, src, dst, link = wander
            now[mid].remove(src)
            arriving.append((mid, dst))
            flickers += ev.links[link] == "flaky"
            events.append({"type": "wander", "msg": mid, "from": src, "to": dst, "copy": False})
    for mid, dst in arriving:
        if dst not in now[mid]:
            now[mid].append(dst)
    reached = set(got)
    for mid, dst in arriving:
        if (mid, dst) in ev.wanted and (mid, dst) not in got:
            if beat <= ev.by(mid):
                reached.add((mid, dst))
                events.append({"type": "arrive", "msg": mid, "to": dst})
            else:
                events.append({"type": "late", "msg": mid, "to": dst})
    places = tuple(tuple(sorted(now[m], key=net.ORDER.index)) for m in ev.ids)
    echo = flickers if "echo" in ev.faults else 0
    return (places, frozenset(reached), beat + 1, held, echo), events


def _wander(ev, state):
    """What Wick sends on its own when a beat would be silent."""
    places, got, beat, _mem, _echo = state
    for mid, here in zip(ev.ids, places):
        if all((mid, d) in got for d in ev.msgs[mid]["to"]):
            continue
        src = here[0]
        for link in ev.order:
            a, b = link.split("-")
            if src in (a, b) and ev.works(link, beat) and not ("ignores" in ev.faults and link == ev.ignored):
                return mid, src, b if src == a else a, link
    return None


def replay(ev, beats):
    """Play a list of beats from the start, checking every line: the final state, or None if any line is not allowed."""
    state = start(ev)
    for lines in beats:
        if not isinstance(lines, (list, tuple)) or len(lines) > 8 or finished(ev, state):
            return None
        said = []
        for token in lines:
            if not isinstance(token, str) or refusal(ev, state, said, token):
                return None
            said.append(token)
        state, _events = play(ev, state, said)
    return state


def lines_in(beats):
    return sum(cost(t) for lines in beats for t in lines)
