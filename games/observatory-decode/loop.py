"""The repeating signal. No DOM. A loop is a ring of pulses "0", "1" (and "2" in some bands); a snatch is a piece of it, "?" where static hid a pulse.

`places` is a list with one entry per snatch: the slot where it starts, or None. Slot numbers count from 0 and go round."""

PULSES = {"0": "dot", "1": "bar", "2": "diamond"}


def cover(ring_size, snatches, places):
    """The loop the placed snatches describe: a list with a pulse or "" per slot, or None when two of them disagree."""
    ring = [""] * ring_size
    for text, at in zip(snatches, places):
        if at is None:
            continue
        for i, pulse in enumerate(text):
            slot = (at + i) % ring_size
            if pulse == "?":
                continue
            if ring[slot] and ring[slot] != pulse:
                return None
            ring[slot] = pulse
    return ring


def clash(ring_size, snatches, places, which, at):
    """The first slot where snatch `which` put at `at` disagrees with the others, or -1."""
    others = [None if i == which else p for i, p in enumerate(places)]
    ring = cover(ring_size, snatches, others)
    for i, pulse in enumerate(snatches[which]):
        slot = (at + i) % ring_size
        if pulse != "?" and ring[slot] and ring[slot] != pulse:
            return slot
    return -1


def loops(ring_size, snatches, limit=2):
    """Every loop that holds all the snatches, the first one (the call sign) at slot 0: a set of strings, "." where no snatch decides.
    Stops at `limit`."""
    found = set()
    ring = [""] * ring_size

    def walk(n):
        if n == len(snatches):
            found.add("".join(p or "." for p in ring))
            return
        for at in range(ring_size) if n else (0,):
            changed = []
            for i, pulse in enumerate(snatches[n]):
                slot = (at + i) % ring_size
                if pulse == "?":
                    continue
                if not ring[slot]:
                    ring[slot] = pulse
                    changed.append(slot)
                elif ring[slot] != pulse:
                    break
            else:
                walk(n + 1)
            for slot in changed:
                ring[slot] = ""
            if len(found) >= limit:
                return

    walk(0)
    return found


def letters(ring, size, key):
    """The letters of each whole group, "·" where a pulse is still unknown."""
    out = []
    for i in range(0, len(ring), size):
        group = "".join(ring[i:i + size])
        out.append(key.get(group, "·") if len(group) == size else "·")
    return out


def words(text):
    return " ".join("static" if p == "?" else PULSES[p] for p in text)
