"""Dev tool: count the orders that obey each memory's rules and try the no-guessing solver.

    /usr/bin/python3 games/memory-archivist/tools/orders.py [memory ids]

A good memory has exactly one order, equal to the written one, and `propagate` finds it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import memories  # noqa: E402
import rules  # noqa: E402


def report(memory_id):
    mem = rules.Memory(memories.BY_ID[memory_id])
    found = rules.count_orders(mem, limit=4)
    reasoned = rules.propagate(mem)
    good = found == [mem.solution] and reasoned == mem.solution
    return good, "%s %-26s orders=%d propagation=%s" % (memory_id, mem.title, len(found), "ok" if reasoned == mem.solution else "stuck"), found, mem


if __name__ == "__main__":
    bad = 0
    for memory_id in sys.argv[1:] or memories.ORDER:
        good, line, found, mem = report(memory_id)
        bad += not good
        if not good:
            print(line)
            written = {k: i + 1 for i, k in enumerate(mem.solution)}
            for order in found:
                print("    ", [written[k] for k in order])
    print("%d memories checked, %d not yet unique and deducible" % (len(sys.argv[1:] or memories.ORDER), bad))
